# Takes in an input and output directory. 
# The input directory is recursively searched and all the pdf files. 
# Each pdf file gets a folder in the output directory containing all the converted to Latex files, page wise.

from transformers import AutoProcessor, VisionEncoderDecoderModel
from huggingface_hub import hf_hub_download
import torch
from typing import Optional, List
import io
import fitz
from pathlib import Path
from PIL import Image
from transformers import StoppingCriteria, StoppingCriteriaList
from collections import defaultdict
import os

def find_pdf_files(directory):
    pdf_files = []
    for root, _, files in os.walk(directory):
        for file in files:
            if file.lower().endswith('.pdf'):
                pdf_files.append(os.path.join(root, file))
    return pdf_files

def rasterize_paper(
    pdf: Path,
    outpath: Optional[Path] = None,
    dpi: int = 96,
    return_pil=False,
    pages=None,
) -> Optional[List[io.BytesIO]]:
    """
    Rasterize a PDF file to PNG images.

    Args:
        pdf (Path): The path to the PDF file.
        outpath (Optional[Path], optional): The output directory. If None, the PIL images will be returned instead. Defaults to None.
        dpi (int, optional): The output DPI. Defaults to 96.
        return_pil (bool, optional): Whether to return the PIL images instead of writing them to disk. Defaults to False.
        pages (Optional[List[int]], optional): The pages to rasterize. If None, all pages will be rasterized. Defaults to None.

    Returns:
        Optional[List[io.BytesIO]]: The PIL images if `return_pil` is True, otherwise None.
    """

    pillow_images = []
    if outpath is None:
        return_pil = True
    try:
        if isinstance(pdf, (str, Path)):
            pdf = fitz.open(pdf)
        if pages is None:
            pages = range(len(pdf))
            
        for i in pages:
            pixmap = pdf[i].get_pixmap(dpi=dpi)
            
            page_bytes: bytes = pdf[i].get_pixmap(dpi=dpi).pil_tobytes(format="PNG")
            
            if return_pil:
                pillow_images.append(io.BytesIO(page_bytes))
            else:
                with (outpath / ("%02d.png" % (i + 1))).open("wb") as f:
                    f.write(page_bytes)
    except Exception:
        pass
    if return_pil:
        return pillow_images

class RunningVarTorch:
    def __init__(self, L=15, norm=False):
        self.values = None
        self.L = L
        self.norm = norm

    def push(self, x: torch.Tensor):
        assert x.dim() == 1
        if self.values is None:
            self.values = x[:, None]
        elif self.values.shape[1] < self.L:
            self.values = torch.cat((self.values, x[:, None]), 1)
        else:
            self.values = torch.cat((self.values[:, 1:], x[:, None]), 1)

    def variance(self):
        if self.values is None:
            return
        if self.norm:
            return torch.var(self.values, 1) / self.values.shape[1]
        else:
            return torch.var(self.values, 1)

class StoppingCriteriaScores(StoppingCriteria):
    def __init__(self, threshold: float = 0.015, window_size: int = 200):
        super().__init__()
        self.threshold = threshold
        self.vars = RunningVarTorch(norm=True)
        self.varvars = RunningVarTorch(L=window_size)
        self.stop_inds = defaultdict(int)
        self.stopped = defaultdict(bool)
        self.size = 0
        self.window_size = window_size

    @torch.no_grad()
    def __call__(self, input_ids: torch.LongTensor, scores: torch.FloatTensor):
        last_scores = scores[-1]
        self.vars.push(last_scores.max(1)[0].float().cpu())
        self.varvars.push(self.vars.variance())
        self.size += 1
        if self.size < self.window_size:
            return False

        varvar = self.varvars.variance()
        for b in range(len(last_scores)):
            if varvar[b] < self.threshold:
                if self.stop_inds[b] > 0 and not self.stopped[b]:
                    self.stopped[b] = self.stop_inds[b] >= self.size
                else:
                    self.stop_inds[b] = int(
                        min(max(self.size, 1) * 1.15 + 150 + self.window_size, 4095)
                    )
            else:
                self.stop_inds[b] = 0
                self.stopped[b] = False
        return all(self.stopped.values()) and len(self.stopped) > 0

processor = AutoProcessor.from_pretrained("facebook/nougat-small")
model = VisionEncoderDecoderModel.from_pretrained("facebook/nougat-small")
print("model is fetched")
device = "cuda" if torch.cuda.is_available() else "cpu"
print("cude is set", device)
model.to(device)
folder_path = 'shared_data/SelectiveDataForPreTrain/books-lectures'
output_folder_path = 'output'
pdf_files = find_pdf_files(folder_path)

for file in pdf_files:
    directory, file_name = os.path.split(file)
    relative_path = os.path.relpath(directory, output_folder_path)
    pdf_base_name = os.path.splitext(file_name)[0]
    
    relative_path = relative_path.replace("../shared_data/", "")
    dest_dir = os.path.join(output_folder_path, relative_path, pdf_base_name)

    images = rasterize_paper(pdf=file, return_pil=True)
    
    Path(dest_dir).mkdir(parents=True, exist_ok=True)

    existing_tex_pages = {
        int(f.split('_')[-1].split('.')[0])
        for f in os.listdir(dest_dir)
        if f.startswith('page_') and f.endswith('.tex') and f.split('_')[-1].split('.')[0].isdigit()
    }
    
    total_pages = len(images)
    print(f"\nFile Name: {pdf_base_name}\nTotal pages: {total_pages}\nAlready done: {sorted(existing_tex_pages)}")


    

    for idx, img_buffer in enumerate(images):
        page_num = idx + 1
        if page_num in existing_tex_pages:
            continue

        image = Image.open(img_buffer)
        pixel_values = processor(images=image, return_tensors="pt").pixel_values

        outputs = model.generate(
            pixel_values.to(device),
            min_length=1,
            max_length=3584,
            bad_words_ids=[[processor.tokenizer.unk_token_id]],
            return_dict_in_generate=True,
            output_scores=True,
            stopping_criteria=StoppingCriteriaList([StoppingCriteriaScores()]),
        )

        generated = processor.batch_decode(outputs[0], skip_special_tokens=True)[0]
        generated = processor.post_process_generation(generated, fix_markdown=False)

        output_path = os.path.join(dest_dir, f'page_{page_num}.tex')
        print(output_path)
        with open(output_path, 'w') as f:
            f.write(generated)
            print(f"Generated LaTeX for {file_name} page {page_num}")










# for file in pdf_files:
#     directory, file_name = os.path.split(file)
#     relative_path = os.path.relpath(directory, 'E:\INTERNSHIP\IITM\LinAlg\outs')
#     pdf_base_name = os.path.splitext(file_name)[0]
#     dest_dir = os.path.join(output_folder_path, relative_path, pdf_base_name)
#     dest_dir = dest_dir.replace(r"..\shared_data\\", "").replace("..\\shared_data\\", "")
    

#     images = rasterize_paper(pdf=file, return_pil=True)
#     if os.path.exists(dest_dir):
#         Path(dest_dir).mkdir(parents=True, exist_ok=True)
    
#     # Check if the output directory exists and how many pages have been processed. Then start from the next page.
    
#     print(f"\nFile Name:{pdf_base_name}\nTotal pages: {len(images)}")
#     for idx, img_buffer in enumerate(images):
#         image = Image.open(img_buffer)
#         pixel_values = processor(images=image, return_tensors="pt").pixel_values

#         outputs = model.generate(
#             pixel_values.to(device),
#             min_length=1,
#             max_length=3584,
#             bad_words_ids=[[processor.tokenizer.unk_token_id]],
#             return_dict_in_generate=True,
#             output_scores=True,
#             stopping_criteria=StoppingCriteriaList([StoppingCriteriaScores()]),
#         )

#         generated = processor.batch_decode(outputs[0], skip_special_tokens=True)[0]
#         generated = processor.post_process_generation(generated, fix_markdown=False)

#         output_path = os.path.join(dest_dir, f'page_{idx+1}.tex')
#         with open(output_path, 'w') as f:
#             f.write(generated)
#             print(f"Generated LaTeX for {file_name} page {idx+1}")
