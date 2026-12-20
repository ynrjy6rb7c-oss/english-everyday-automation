
import asyncio
import subprocess
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1080, 1920
WORK = Path("work")
OUTPUT = Path("output")

WORK.mkdir(exist_ok=True)
OUTPUT.mkdir(exist_ok=True)

ENGLISH_VOICES = [
    "en-US-GuyNeural",
    "en-US-JennyNeural",
]
SPANISH_VOICE = "es-ES-ElviraNeural"

DIALOGUE = [
    {
        "speaker": "INTERVIEWER",
        "english": "Good morning. Please, have a seat.",
        "spanish": "Buenos días. Por favor, tome asiento.",
        "voice": 0,
    },
    {
        "speaker": "CANDIDATE",
        "english": "Good morning. Thank you for meeting with me.",
        "spanish": "Buenos días. Gracias por reunirse conmigo.",
        "voice": 1,
    },
    {
        "speaker": "INTERVIEWER",
        "english": "Can you tell me about your work experience?",
        "spanish": "¿Puede hablarme de su experiencia laboral?",
        "voice": 0,
    },
    {
        "speaker": "CANDIDATE",
        "english": "I have experience in sales and customer service.",
        "spanish": "Tengo experiencia en ventas y atención al cliente.",
        "voice": 1,
    },
]


def font(size):
    return ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        size
    )


def draw_wrapped(draw, text, center, max_width, size, color):
    f = font(size)
    words = text.split()
    lines = []
    current = ""

    for word in words:
        test = (current + " " + word).strip()
        if draw.textlength(test, font=f) <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word

    if current:
        lines.append(current)

    line_height = size + 22
    total_height = len(lines) * line_height
    y = center[1] - total_height / 2

    for line in lines:
        draw.text(
            (center[0], y),
            line,
            font=f,
            fill=color,
            anchor="mt"
        )
        y += line_height


def make_scene(speaker, phrase, mode, number):
    image = Image.new("RGB", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(image)

    # Cinematic office background
    for y in range(HEIGHT):
        ratio = y / HEIGHT
        color = (
            int(16 + 15 * ratio),
            int(29 + 20 * ratio),
            int(48 + 25 * ratio),
        )
        draw.line((0, y, WIDTH, y), fill=color)

    # Office windows
    draw.rounded_rectangle(
        (65, 130, 1015, 780),
        radius=25,
        fill=(43, 76, 105),
        outline=(150, 180, 200),
        width=8
    )

    draw.line((540, 135, 540, 775), fill=(150, 180, 200), width=8)
    draw.line((70, 450, 1010, 450), fill=(150, 180, 200), width=8)

    # Two illustrated people
    # Left person
    draw.ellipse((190, 430, 390, 630), fill=(190, 135, 105))
    draw.pieslice((185, 405, 395, 635), 180, 360, fill=(35, 30, 28))
    draw.rounded_rectangle(
        (115, 625, 465, 1040),
        radius=90,
        fill=(35, 75, 125)
    )

    # Right person
    draw.ellipse((690, 430, 890, 630), fill=(205, 155, 125))
    draw.pieslice((680, 400, 900, 640), 180, 360, fill=(55, 35, 30))
    draw.rounded_rectangle(
        (615, 625, 965, 1040),
        radius=90,
        fill=(35, 110, 90)
    )

    # Interview desk
    draw.rounded_rectangle(
        (60, 960, 1020, 1080),
        radius=25,
        fill=(105, 70, 48)
    )
    draw.rectangle((130, 1070, 180, 1240), fill=(75, 50, 38))
    draw.rectangle((900, 1070, 950, 1240), fill=(75, 50, 38))

    # Text panel
    draw.rounded_rectangle(
        (65, 1250, 1015, 1750),
        radius=40,
        fill=(20, 35, 58),
        outline=(255, 190, 65),
        width=5
    )

    if mode == "english":
        heading = f"ENGLISH DIALOGUE  |  {speaker}"
        color = (255, 255, 255)
    else:
        heading = "SPANISH TRANSLATION"
        color = (255, 205, 90)

    draw.text(
        (WIDTH // 2, 1340),
        heading,
        font=font(34),
        fill=(255, 190, 65),
        anchor="mm"
    )

    draw_wrapped(
        draw,
        phrase,
        (WIDTH // 2, 1530),
        820,
        55,
        color
    )

    draw.text(
        (WIDTH // 2, 1810),
        "ENGLISH EVERYDAY",
        font=font(38),
        fill=(220, 230, 240),
        anchor="mm"
    )

    path = WORK / f"scene_{number}.png"
    image.save(path)
    return path


async def create_audio(text, voice, path):
    communicator = edge_tts.Communicate(
        text,
        voice,
        rate="-5%",
        volume="+0%"
    )
    await communicator.save(str(path))


def run(command):
    subprocess.run(command, check=True)


def make_clip(image_path, audio_path, clip_path):
    run([
        "ffmpeg", "-y",
        "-loop", "1",
        "-framerate", "30",
        "-i", str(image_path),
        "-i", str(audio_path),
        "-vf",
        "zoompan=z='min(zoom+0.0007,1.06)':"
        "x='iw/2-(iw/zoom/2)':"
        "y='ih/2-(ih/zoom/2)':"
        "d=1:s=1080x1920:fps=30,"
        "format=yuv420p",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-tune", "stillimage",
        "-c:a", "aac",
        "-b:a", "128k",
        "-shortest",
        "-movflags", "+faststart",
        str(clip_path)
    ])


async def main():
    clips = []
    number = 0

    for index, item in enumerate(DIALOGUE, start=1):
        print(f"Creating dialogue {index}")

        # English dialogue
        number += 1
        image = make_scene(
            item["speaker"],
            item["english"],
            "english",
            number
        )

        audio = WORK / f"audio_{number}.mp3"
        clip = WORK / f"clip_{number}.mp4"

        await create_audio(
            item["english"],
            ENGLISH_VOICES[item["voice"]],
            audio
        )

        make_clip(image, audio, clip)
        clips.append(clip)

        # Spanish translation
        number += 1
        image = make_scene(
            item["speaker"],
            item["spanish"],
            "spanish",
            number
        )

        audio = WORK / f"audio_{number}.mp3"
        clip = WORK / f"clip_{number}.mp4"

        await create_audio(
            item["spanish"],
            SPANISH_VOICE,
            audio
        )

        make_clip(image, audio, clip)
        clips.append(clip)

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
        "-b:a", "128k",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(final_video)
    ])

    print("SUCCESS! VIDEO CREATED:", final_video)


if __name__ == "__main__":
    asyncio.run(main())
