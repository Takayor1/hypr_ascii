#!/usr/bin/env python
import cv2
import time
import os
import sys
import subprocess

# Настройки путей (Прописаны жестко, чтобы ничего не ломалось)
VIDEO_PATH = "/home/takayori/hypr_ascii/bad_apple.mp4"
ASCII_CHARS = [" ", ".", ":", "-", "=", "+", "*", "%", "@"]

def get_terminal_size():
    try:
        columns, lines = os.get_terminal_size()
        return columns, lines
    except OSError:
        return 80, 40

def main():
    # Проверяем, на месте ли видеофайл
    if not os.path.exists(VIDEO_PATH):
        print(f"Ошибка: Видео не найдено по пути: {VIDEO_PATH}")
        print("Пожалуйста, убедитесь, что файл bad_apple.mp4 лежит в этой папке.")
        print("Нажмите Enter для выхода...")
        input()
        return

    cap = cv2.VideoCapture(VIDEO_PATH)
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_delay = 1.0 / fps

    # Скрываем курсор и очищаем экран
    sys.stdout.write("\033[?25l\033[2J")
    sys.stdout.flush()

    # Запускаем аудио через ffplay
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

            # Пропуск лагающих кадров под звук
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

            resized_frame = cv2.resize(frame, (target_width, target_height))

            ascii_frame = []
            for row in resized_frame:
                ascii_row = []
                for pixel in row:
                    b, g, r = pixel
                    brightness = int(0.299 * r + 0.587 * g + 0.114 * b)
                    char_idx = (brightness * (len(ASCII_CHARS) - 1)) // 255
                    char = ASCII_CHARS[char_idx]
                    ascii_row.append(f"\033[38;2;{r};{g};{b}m{char}")
                ascii_frame.append("".join(ascii_row))
            
            render_output = "\n".join(ascii_frame) + "\033[0m"

            sys.stdout.write("\033[H")
            sys.stdout.write(render_output)
            sys.stdout.flush()

            expected_next_frame_time = start_time + ((current_frame_index + 1) * frame_delay)
            sleep_time = expected_next_frame_time - time.time()
            if sleep_time > 0:
                time.sleep(sleep_time)

    except KeyboardInterrupt:
        pass
    finally:
        # Возвращаем терминал в нормальное состояние
        sys.stdout.write("\033[?25h\033[0m\n")
        sys.stdout.flush()
        cap.release()
        audio_proc.terminate()

if __name__ == "__main__":
    main()
