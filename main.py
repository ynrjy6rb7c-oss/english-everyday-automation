
import asyncio
import os
import subprocess
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw, ImageFont

OUTPUT = Path("output")
WORK = Path("work")
OUTPUT.mkdir(exist_ok=True)
WORK.mkdir(exist_ok=True)

WIDTH, HEIGHT = 1080, 1920
VOICE = "en-US-AriaNeural"

LESSONS = [
    ("Hola", "Hello"),
    ("Gracias", "Thank you"),
    ("Buenos días", "Good morning"),
    ("¿Cómo estás?", "How are you?"),
    ("Hasta luego", "See you later"),
]


def get_font(size):
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    return ImageFont.truetype(path, size)


def make_image(spanish, english, number):
    image = Image.new("RGB", (WIDTH, HEIGHT), (13, 25, 48))
    draw = ImageDraw.Draw(image)

    # Background gradient
    for y in range(HEIGHT):
        ratio = y / HEIGHT
        color = (
            int(13 + 15 * ratio),
            int(25 + 10 * ratio),
            int(48 + 35 * ratio),
        )
        draw.line((0, y, WIDTH, y), fill=color)

    # Decorative shapes
    draw.ellipse((760, 100, 1200, 540), fill=(25, 55, 90))
    draw.ellipse((-180, 1400, 300, 1880), fill=(25, 55, 90))

    draw.text(
        (WIDTH // 2, 300),
        "ENGLISH EVERYDAY",
        font=get_font(48),
        fill=(255, 190, 65),
        anchor="mm",
    )

    draw.text(
        (WIDTH // 2, 650),
        f"LESSON {number}",
        font=get_font(42),
        fill=(180, 200, 225),
        anchor="mm",
    )

    draw.rounded_rectangle(
        (90, 790, 990, 1080),
        radius=35,
        fill=(30, 48, 76),
    )
    draw.text(
        (WIDTH // 2, 935),
        spanish,
        font=get_font(72),
        fill="white",
        anchor="mm",
    )

    draw.text(
        (WIDTH // 2, 1190),
        "IN ENGLISH",
        font=get_font(38),
        fill=(255, 190, 65),
        anchor="mm",
    )

    draw.rounded_rectangle(
        (90, 1280, 990, 1570),
        radius=35,
        fill=(20, 110, 85),
    )
    draw.text(
        (WIDTH // 2, 1425),
        english,
        font=get_font(68),
        fill="white",
        anchor="mm",
    )

    draw.text(
        (WIDTH // 2, 1740),
        "LIKE  •  SUBSCRIBE",
        font=get_font(38),
        fill=(255, 255, 255),
        anchor="mm",
    )

    path = WORK / f"slide_{number}.png"
    image.save(path)
    return path


async def make_audio(text, path):
    speech = edge_tts.Communicate(
        text,
        VOICE,
        rate="-5%",
    )
    await speech.save(str(path))


def run(command):
    subprocess.run(command, check=True)


async def main():
    clips = []

    for number, (spanish, english) in enumerate(LESSONS, start=1):
        print(f"Creating lesson {number}: {spanish} -> {english}")

        image_path = make_image(spanish, english, number)
        audio_path = WORK / f"audio_{number}.mp3"
        clip_path = WORK / f"clip_{number}.mp4"

        narration = f"In Spanish, {spanish}. In English, {english}."
        await make_audio(narration, audio_path)

        run([
            "ffmpeg", "-y",
            "-loop", "1",
            "-framerate", "30",
            "-i", str(image_path),
            "-i", str(audio_path),
            "-vf",
            "zoompan=z='min(zoom+0.0005,1.08)':"
            "x='iw/2-(iw/zoom/2)':"
            "y='ih/2-(ih/zoom/2)':"
            "d=1:s=1080x1920:fps=30,format=yuv420p",
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-tune", "stillimage",
            "-c:a", "aac",
            "-b:a", "128k",
            "-shortest",
            "-movflags", "+faststart",
            str(clip_path),
        ])

        clips.append(clip_path)

    list_path = WORK / "clips.txt"
    with open(list_path, "w", encoding="utf-8") as file:
        for clip in clips:
            file.write(f"file '{clip.resolve()}'\n")

    final_video = OUTPUT / "english_everyday.mp4"

    run([
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(list_path),
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-c:a", "aac",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(final_video),
    ])

    print(f"VIDEO READY: {final_video}")


if __name__ == "__main__":
    asyncio.run(main())
