# -*- coding: utf-8 -*-
"""
Porcupine + VAD 多线程版本
生产者-消费者模式，避免阻塞
"""
import pvporcupine
import pyaudio
import struct
import sys
import os
import threading
import queue
from datetime import datetime
from collections import deque
import numpy as np
import torch

# Fix encoding issue for Windows
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')
    os.system('')

from silero_vad import load_silero_vad

ACCESS_KEY = "e9XiHHtGlAp73i33MzTA1bkNMOW1SzRd7Ry1LxVIGVtzWasBJv2Qig=="

# 全局队列
audio_queue = queue.Queue(maxsize=100)  # 音频帧队列
result_queue = queue.Queue()  # 检测结果队列

# 全局标志
running = True


def audio_producer(audio_stream, frame_length):
    """音频生产者线程：专门读取麦克风"""
    global running
    print("[音频线程] 启动", flush=True)

    while running:
        try:
            # 读取音频帧
            pcm_bytes = audio_stream.read(frame_length, exception_on_overflow=False)
            pcm = struct.unpack_from("h" * frame_length, pcm_bytes)

            # 放入队列（非阻塞）
            try:
                audio_queue.put_nowait(pcm)
            except queue.Full:
                # 队列满了，丢弃最旧的
                try:
                    audio_queue.get_nowait()
                    audio_queue.put_nowait(pcm)
                except queue.Empty:
                    pass
        except Exception as e:
            print(f"[音频线程] 错误: {e}", flush=True)
            break

    print("[音频线程] 停止", flush=True)


def detector_worker(vad_model, porcupine, sample_rate):
    """检测工作线程：VAD + 唤醒词检测"""
    global running
    print("[检测线程] 启动", flush=True)

    # 状态机
    STATE_WAITING = "等待"
    STATE_DETECTING = "检测中"
    current_state = STATE_WAITING

    audio_buffer = deque(maxlen=30)
    silence_count = 0
    SILENCE_THRESHOLD = 10

    frame_count = 0

    while running:
        try:
            # 从队列取音频帧（阻塞等待）
            pcm = audio_queue.get(timeout=0.1)
            frame_count += 1

            # VAD 检测
            pcm_float = np.array(pcm, dtype=np.float32) / 32768.0
            audio_tensor = torch.from_numpy(pcm_float).unsqueeze(0)

            with torch.no_grad():
                speech_prob = vad_model(audio_tensor, sample_rate).item()

            is_speech = speech_prob > 0.5

            # 状态机
            if current_state == STATE_WAITING:
                if is_speech:
                    current_state = STATE_DETECTING
                    silence_count = 0
                    audio_buffer.clear()
                    result_queue.put({
                        'type': 'speech_start',
                        'vad': speech_prob,
                        'frame': frame_count
                    })

            elif current_state == STATE_DETECTING:
                audio_buffer.append(pcm)

                # 只检测最新的一帧（不遍历缓存，避免延迟）
                keyword_index = porcupine.process(pcm)

                if keyword_index >= 0:
                    result_queue.put({
                        'type': 'detection',
                        'keyword': 'jarvis',
                        'vad': speech_prob,
                        'frame': frame_count,
                        'time': datetime.now()
                    })

                # 检查静音
                if not is_speech:
                    silence_count += 1
                    if silence_count >= SILENCE_THRESHOLD:
                        current_state = STATE_WAITING
                        result_queue.put({
                            'type': 'speech_end',
                            'frame': frame_count
                        })
                else:
                    silence_count = 0

            # 每100帧报告状态
            if frame_count % 100 == 0:
                result_queue.put({
                    'type': 'status',
                    'state': current_state,
                    'queue_size': audio_queue.qsize(),
                    'frame': frame_count
                })

        except queue.Empty:
            continue
        except Exception as e:
            print(f"[检测线程] 错误: {e}", flush=True)

    print("[检测线程] 停止", flush=True)


def result_printer():
    """结果打印线程：专门处理输出"""
    global running
    print("[打印线程] 启动", flush=True)

    detection_count = 0
    last_detection_time = None

    while running:
        try:
            result = result_queue.get(timeout=0.1)

            if result['type'] == 'speech_start':
                print(f"\n[语音开始] VAD={result['vad']:.2f}", flush=True)

            elif result['type'] == 'speech_end':
                print(f"[语音结束]", flush=True)

            elif result['type'] == 'detection':
                detection_count += 1
                now = result['time']

                print("\n" + "=" * 70, flush=True)
                print(f"✓✓✓ 检测到唤醒词: {result['keyword']} ✓✓✓", flush=True)
                print(f"  时间: {now.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]}", flush=True)
                print(f"  VAD: {result['vad']:.2f}", flush=True)

                if last_detection_time:
                    interval = (now - last_detection_time).total_seconds()
                    print(f"  间隔: {interval:.2f} 秒", flush=True)

                last_detection_time = now
                print("=" * 70, flush=True)

            elif result['type'] == 'status':
                status_icon = "🎤" if result['state'] == "检测中" else "⏸️"
                print(f"\r{result['frame']}帧 {status_icon} 队列:{result['queue_size']:2d}",
                      end='', flush=True)

        except queue.Empty:
            continue

    print("\n[打印线程] 停止", flush=True)


def main():
    global running

    print("=" * 70, flush=True)
    print("Porcupine + VAD 多线程版本", flush=True)
    print("=" * 70, flush=True)

    # 初始化
    print("\n正在初始化...", flush=True)

    vad_model = load_silero_vad()
    print("✓ VAD 模型加载成功", flush=True)

    porcupine = pvporcupine.create(
        access_key=ACCESS_KEY,
        keywords=["jarvis"],
        sensitivities=[0.9]
    )
    print("✓ Porcupine 初始化成功", flush=True)

    pa = pyaudio.PyAudio()
    audio_stream = pa.open(
        rate=porcupine.sample_rate,
        channels=1,
        format=pyaudio.paInt16,
        input=True,
        frames_per_buffer=porcupine.frame_length,
        input_device_index=None
    )
    print("✓ 音频流打开成功", flush=True)

    print("\n" + "=" * 70, flush=True)
    print("🎤 开始监听（多线程）...", flush=True)
    print("=" * 70, flush=True)
    print(f"当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", flush=True)
    print("开始说话...\n", flush=True)

    # 启动线程
    producer_thread = threading.Thread(
        target=audio_producer,
        args=(audio_stream, porcupine.frame_length),
        daemon=True
    )

    detector_thread = threading.Thread(
        target=detector_worker,
        args=(vad_model, porcupine, porcupine.sample_rate),
        daemon=True
    )

    printer_thread = threading.Thread(
        target=result_printer,
        daemon=True
    )

    producer_thread.start()
    detector_thread.start()
    printer_thread.start()

    # 主线程等待 Ctrl+C
    try:
        while True:
            import time
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("\n\n正在停止...", flush=True)
        running = False

        # 等待线程结束
        producer_thread.join(timeout=1)
        detector_thread.join(timeout=1)
        printer_thread.join(timeout=1)

    finally:
        print("释放资源...", flush=True)
        audio_stream.stop_stream()
        audio_stream.close()
        pa.terminate()
        porcupine.delete()
        print("✓ 完成", flush=True)


if __name__ == "__main__":
    main()
