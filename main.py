import os
import sys
import re
from random import randint
from time import sleep
from pytubefix import YouTube
from tqdm import tqdm
from ffmpeg_progress_yield import FfmpegProgress
import cv2 as cv
import shutil

# ---------------------- Hardcoded Settings ----------------------
BASE_PATH = "output_folder"       # 🔹 Change to your save location
LINKS = [
    "https://www.youtube.com/shorts/GEvqFuDL6lE",   # YouTube link 1
    "https://www.youtube.com/shorts/xQknAlRnaM4"
]
FPS = 2                   # 🔹 Frames per second
WIDTH_HEIGHT = (720, 1280) # 🔹 Resize frames to (width, height) → None = original

# ---------------------- FFmpeg Check ----------------------
if not shutil.which("ffmpeg"):
    raise EnvironmentError("❌ FFmpeg not found! Please install FFmpeg and add it to PATH.")

# ---------------------- Ensure Save Paths ----------------------
def ensure_dirs(base_path):
    image_path = os.path.join(base_path, "image")
    video_path = os.path.join(base_path, "video")
    os.makedirs(image_path, exist_ok=True)
    os.makedirs(video_path, exist_ok=True)
    return image_path, video_path

# ---------------------- YouTube Download ----------------------
def resolution_find(url):
    try:
        yt = YouTube(url)
        filters = yt.streams.filter(only_video=True, file_extension="mp4", adaptive=True).order_by("resolution")
        resolutions = {stream.resolution for stream in filters}
        cleaned = [int(r.replace("p", "")) for r in resolutions if r]
        cleaned.sort(reverse=True)  # highest first
        return [f"{r}p" for r in cleaned]
    except Exception as e:
        print(f"❌ Failed to fetch resolutions for {url} → {e}")
        return []

def youtube_download(video_folder, link):
    try:
        yt = YouTube(link)
        print(f"\n📺 Video Title: {yt.title}")
    except Exception as e:
        print(f"❌ Video unavailable or failed: {link} → {e}")
        return None

    resolutions = resolution_find(link)
    if not resolutions:
        print(f"❌ No downloadable streams for: {link}")
        return None

    chosen_res = resolutions[0]  # pick highest resolution
    safe_title = re.sub(r'[\\/*?:"<>|]', "_", yt.title)
    filename = f"{safe_title}_{chosen_res}.mp4"

    try:
        print(f"⬇️ Downloading {filename} ...")
        stream = yt.streams.filter(res=chosen_res).first()
        stream.download(output_path=video_folder, filename=filename)
        print("✅ Download complete.")
        sleep(randint(1, 2))
        return os.path.join(video_folder, filename)
    except Exception as e:
        print(f"❌ Download failed: {link} → {e}")
        return None

# ---------------------- Video to Images ----------------------
def convert_to_images(video_path, image_base_path, dimensions, fps):
    if video_path is None or not os.path.exists(video_path):
        print(f"❌ Skipping invalid video: {video_path}")
        return

    try:
        name = os.path.splitext(os.path.basename(video_path))[0]
        save_dir = os.path.join(image_base_path, name)
        os.makedirs(save_dir, exist_ok=True)

        video = cv.VideoCapture(video_path)
        width = int(video.get(cv.CAP_PROP_FRAME_WIDTH))
        height = int(video.get(cv.CAP_PROP_FRAME_HEIGHT))
        video.release()

        if dimensions is None:
            vf_filter = f"scale={width}:{height},fps={fps}"
        else:
            vf_filter = f"scale={dimensions[0]}:{dimensions[1]},fps={fps}"

        output_pattern = os.path.join(save_dir, f"{name}-%03d.jpg")
        cmd = ["ffmpeg", "-i", video_path, "-vf", vf_filter, output_pattern]

        print(f"🖼️ Converting '{name}' to frames...")
        ff = FfmpegProgress(cmd)
        with tqdm(total=100, position=0, desc="Progress") as pbar:
            for progress in ff.run_command_with_progress():
                pbar.update(progress - pbar.n)

        print(f"✅ Frames saved to: {save_dir}")
    except FileNotFoundError:
        print(f"❌ FFmpeg not found while converting: {video_path}")
    except Exception as e:
        exc_type, exc_obj, exc_tb = sys.exc_info()
        fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
        print(f"❌ Error: {e} ({exc_type}, {fname}, line {exc_tb.tb_lineno})")

# ---------------------- Main ----------------------
def main():
    image_path, video_path = ensure_dirs(BASE_PATH)

    for input_value in LINKS:
        if input_value.startswith("http://") or input_value.startswith("https://"):
            downloaded_video = youtube_download(video_path, input_value)
            convert_to_images(downloaded_video, image_path, WIDTH_HEIGHT, FPS)
        elif os.path.exists(input_value):
            print(f"\n🎞️ Using local video file: {input_value}")
            convert_to_images(input_value, image_path, WIDTH_HEIGHT, FPS)
        else:
            print(f"❌ Skipping invalid input: {input_value}")

if __name__ == "__main__":
    main()
