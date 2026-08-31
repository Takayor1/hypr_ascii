#!/usr/bin/env python
import cv2
import time
import os
import sys
import subprocess
import numpy as np

VIDEO_PATH = "/home/takayori/hypr_ascii/bad_apple.mp4"

# 70-символьный профессиональный градиент
ASCII_CHARS = "$@B%8&WM#*oahkbdpqwmZO0QLCJUYXzcvunxrjft/\|()1{}[]?-_+~<>i!lI;:,\"^`'. "
ASCII_ARRAY = np.array([ord(c) for c in ASCII_CHARS], dtype=np.uint8)
CHAR_COUNT = len(ASCII_CHARS)

def get_terminal_size():
    try:
        columns, lines = os.get_terminal_size()
        return columns, lines
    except OSError:
        return 80, 40

def main():
    if not os.path.exists(VIDEO_PATH):
        print(f"Ошибка: Видео не найдено по пути: {VIDEO_PATH}")
        return

    cap = cv2.VideoCapture(VIDEO_PATH)
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_delay = 1.0 / fps

    sys.stdout.write("\033[?25l\033[2J")
    sys.stdout.flush()

    audio_proc = subprocess.Popen(
        ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", VIDEO_PATH],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

    start_time = time.time()
    
    try:
        while cap.isOpened():
            current_time = time.time()
            elapsed_time = current_time - start_time

            target_frame_index = int(elapsed_time * fps)
            current_frame_index = int(cap.get(cv2.CAP_PROP_POS_FRAMES))

            if target_frame_index > current_frame_index:
                while current_frame_index < target_frame_index:
                    cap.grab()
                    current_frame_index += 1
            
            ret, frame = cap.read()
            if not ret:
                break

            term_width, term_height = get_terminal_size()
            target_width = term_width
            target_height = term_height - 1

            # Быстрое сжатие кадра средствами OpenCV
            small_frame = cv2.resize(frame, (target_width, target_height))
            
            # Векторизованное вычисление яркости (Luminance) через NumPy
            b = small_frame[:, :, 0].astype(np.uint32)
            g = small_frame[:, :, 1].astype(np.uint32)
            r = small_frame[:, :, 2].astype(np.uint32)
            brightness = (r * 299 + g * 587 + b * 114) // 1000
            
            # Вычисляем индексы символов для всего кадра сразу
            char_indices = ((255 - brightness) * (CHAR_COUNT - 1)) // 255
            text_chars = ASCII_ARRAY[char_indices]

            # Оптимизированная сборка кадра True Color без медленных циклов Python
            lines = []
            for y in range(target_height):
                row_chars = text_chars[y]
                row_pixels = small_frame[y]
                row_str = "".join(
                    f"\033[38;2;{p[2]};{p[1]};{p[0]}m{chr(c)}" 
                    for p, c in zip(row_pixels, row_chars)
                )
                lines.append(row_str)
                
            render_output = "\033[H" + "\n".join(lines) + "\033[0m"

            sys.stdout.write(render_output)
            sys.stdout.flush()

            expected_next_frame_time = start_time + ((current_frame_index + 1) * frame_delay)
            sleep_time = expected_next_frame_time - time.time()
            if sleep_time > 0:
                time.sleep(sleep_time)

    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\033[?25h\033[0m\n")
        sys.stdout.flush()
        cap.release()
        audio_proc.terminate()

if __name__ == "__main__":
    main()
