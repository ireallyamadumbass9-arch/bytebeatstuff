import tkinter as tk
import numpy as np
import sounddevice as sd
import threading
import queue

SAMPLE_RATE = 8000

command_queue = queue.Queue()

audio_state = {
    "running": False,
    "samples": None,
    "t": 0
}

# ---------------- AUDIO THREAD ----------------
def audio_worker():

    def callback(outdata, frames, time, status):

        try:
            while True:
                cmd, data = command_queue.get_nowait()

                if cmd == "load":
                    audio_state["samples"] = data
                    audio_state["t"] = 0
                    audio_state["running"] = True

                elif cmd == "stop":
                    audio_state["running"] = False

        except queue.Empty:
            pass

        if not audio_state["running"] or audio_state["samples"] is None:
            outdata[:] = np.zeros((frames, 1))
            return

        s = audio_state["samples"]

        idx = (np.arange(frames) + audio_state["t"]) % len(s)
        block = s[idx]

        audio_state["t"] += frames

        outdata[:] = (
            (block.astype(np.float32) - 128) / 128
        ).reshape(-1, 1)

    with sd.OutputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        blocksize=2048,
        callback=callback
    ):
        while True:
            sd.sleep(1000)

threading.Thread(target=audio_worker, daemon=True).start()


# ---------------- ARRAY PARSER ----------------
def extract_array(text):
    start = text.find("[")
    depth = 0

    for i in range(start, len(text)):
        if text[i] == "[":
            depth += 1
        elif text[i] == "]":
            depth -= 1
            if depth == 0:
                return text[start:i+1]

    raise Exception("array not closed")


# ---------------- GUI ----------------
def play():
    text = input_box.get("1.0", tk.END)

    try:
        arr_text = extract_array(text)

        samples = np.array(
            eval(arr_text, {"__builtins__": {}}),
            dtype=np.uint8
        )

        command_queue.put(("load", samples))

    except Exception as e:
        print("load error:", e)


def stop():
    command_queue.put(("stop", None))


root = tk.Tk()
root.title("Bytebeat Player")
root.geometry("500x300")

tk.Label(root, text="Paste Bytebeat Array").pack()

input_box = tk.Text(root, height=10)
input_box.pack(fill="both", expand=True, padx=10)

frame = tk.Frame(root)
frame.pack(pady=10)

tk.Button(frame, text="Play", command=play).pack(side="left", padx=10)
tk.Button(frame, text="Stop", command=stop).pack(side="left", padx=10)

root.mainloop()
