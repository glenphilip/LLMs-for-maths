import requests
from datetime import timedelta
from isodate import parse_duration
from dotenv import load_dotenv
import os
from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound
from pytube import Playlist
import pandas as pd
import re
import time
from itertools import islice
from tqdm import tqdm


load_dotenv()
ytt_api = YouTubeTranscriptApi()
API_KEY = os.getenv('YOUTUBE_API_KEY')
SEARCH_QUERY = 'Linear Algebra'
MAX_RESULTS = 10


# linear_algebra_playlists = {
#     "3B1B": "https://www.youtube.com/playlist?list=PLZHQObOWTQDPD3MizzM2xVFitgF8hE_ab",
#     "Prof Dave": "https://www.youtube.com/playlist?list=PLybg94GvOJ9En46TNCXL2n6SiqRc_iMB8",
#     "Dr. Trefor": "https://www.youtube.com/playlist?list=PLHXZ9OQGMqxfUl0tcqPNTJsb7R6BqSLo6",
#     "nptelhrd": "https://www.youtube.com/playlist?list=PLbMVogVj5nJQ2vsW_hmyvVfO4GYWaaPp7",
#     "Bright Side of Maths": "https://www.youtube.com/playlist?list=PLBh2i93oe2quLc5zaxD0WHzQTGrXMwAI6",
#     "MIT OpenCourseWare": "https://www.youtube.com/playlist?list=PLE7DDD91010BC51F8",
#     "IIT Kanpur - NPTEL": "https://www.youtube.com/playlist?list=PLFW6lRTa1g80fZ1giRbqbe_XdXPdkkyqY",
#     "Wrath of Math": "https://www.youtube.com/playlist?list=PLztBpqftvzxWT5z53AxSqkSaWDhAeToDG",
#     "Khan Academy": "https://www.youtube.com/playlist?list=PLFD0EB975BA0CC1E0"
# }


nptel_playlist = {
    # "iisc_adv_matrix": "https://www.youtube.com/playlist?list=PLEAYkSg4uSQ1roO8hQ800kSgWxhT5jyl3",
    # "applied_ml_analytics": "https://www.youtube.com/playlist?list=PLFW6lRTa1g829epNHKEjb9KdHd2uUtW83",
    # "iit_roorkee_basic": "https://www.youtube.com/playlist?list=PLo2fuKadGpUQx_NbxF_GidK98JmkzMLCx",
    # "jan24_applied": "https://www.youtube.com/playlist?list=PLOzRYVm0a65fh_rqHrLelra4VgaLhE43a",
    # "jan19_basic": "https://www.youtube.com/playlist?list=PLOzRYVm0a65e-_mfWrLHKHY3Fyl707EfJ",
    # "geometry_based": "https://www.youtube.com/playlist?list=PLgMDNELGJ1CaTrBVbwaHoHYlTbyeV-q5c",
    # "nptel_general": "https://www.youtube.com/playlist?list=PL7oBzLzHZ1wXQvQ938Wg1-soq09GywgOw",
    # "applied_general": "https://www.youtube.com/playlist?list=PLyqSpQzTE6M912cneV79Cqsj88E3VBfxt",
    # "matrix_analysis": "https://www.youtube.com/playlist?list=PLLy_2iUCG87BLKl8eISe4fHKdE2_j2B_T",
    # "adv_linear_algebra": "https://www.youtube.com/playlist?list=PLLy_2iUCG87ChONRU6EeO6A2rIzM3HUvG",
    # "abstract_intro": "https://www.youtube.com/playlist?list=PLbRMhDVUMngdVprk_HvTKA_F1pe9UPlEy"
    "yt-probs" : "https://www.youtube.com/playlist?list=PLC58778F28211FA19"
}


def get_playlist_video_ids(playlist_url):
    def extract_video_id(url):
        match = re.search(r"(?:v=|\/)([0-9A-Za-z_-]{11}).*", url)
        return match.group(1) if match else None
    playlist = Playlist(playlist_url)
    playlist._video_regex = re.compile(r"\"url\":\"(/watch\?v=[\w-]*)")
    video_ids = [extract_video_id(video_url) for video_url in playlist.video_urls]
    return video_ids


def get_search_video_ids():
    search_url = f'https://www.googleapis.com/youtube/v3/search'
    search_params = {
        'part': 'snippet',
        'q': SEARCH_QUERY,
        'type': 'video',
        'maxResults': MAX_RESULTS,
        'key': API_KEY
    }

    search_response = requests.get(search_url, params=search_params).json()
    print(search_response)
    video_ids = [item['id']['videoId'] for item in search_response['items']]
    return video_ids


def get_transcripts(video_id):
    try:
        transcript = ytt_api.fetch(video_id, languages=['en'])
        completed_transcript = ''
        for snippet in transcript:
            completed_transcript += snippet.text + '\n'
    except (TranscriptsDisabled, NoTranscriptFound):
        completed_transcript = ''
    except:
        completed_transcript = ''
    return completed_transcript


def get_video_data(video_ids):
    videos_url = 'https://www.googleapis.com/youtube/v3/videos'
    videos_params = {
        'part': 'snippet,contentDetails,statistics',
        'id': ','.join(video_ids),
        'key': API_KEY
    }

    data = []
    videos_response = requests.get(videos_url, params=videos_params).json()
    three_minutes = timedelta(minutes=3)

    for video in videos_response['items']:
        video_data = {}
        video_data['duration'] = parse_duration(video['contentDetails']['duration'])
        if video_data['duration'] > three_minutes:
            video_data['video_id'] = video['id']
            video_data['title'] = video['snippet']['title']
            video_data['duration'] = round(video_data['duration'].total_seconds()/60, 2)
            video_data['comments'] = video['statistics'].get('commentCount', 'N/A')
            video_data['url'] = f"https://www.youtube.com/watch?v={video_data['video_id']}"
            video_data['channel'] = video['snippet']['channelTitle']
            video_data['transcript'] = get_transcripts(video['id'])
            video_data['transcript_length'] = len(video_data['transcript'].split())
            
            # print(video_data['transcript'])
            
            data.append(video_data)

    return data


def batched(iterable, n):
    """Yield successive n-sized chunks from iterable."""
    it = iter(iterable)
    while True:
        batch = list(islice(it, n))
        if not batch:
            break
        yield batch


if __name__ == "__main__":
    for title, playlist_url in nptel_playlist.items():
        print(f"Processing playlist: {title}")
        video_ids = get_playlist_video_ids(playlist_url)
        # video_data = get_video_data(video_ids)

        all_video_data = []
        for batch in tqdm(batched(video_ids, 5)):
            video_data = get_video_data(batch)
            all_video_data.extend(video_data)
            time.sleep(1)

        pd.DataFrame(all_video_data).to_csv(f'/storage/ic39149/math_llm/datasets/nptel/{title}.csv', index=False)