import sys, json, librosa

y, sr = librosa.load(sys.argv[1])
tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
beat_times = librosa.frames_to_time(beat_frames, sr=sr).tolist()

onset_env = librosa.onset.onset_strength(y=y, sr=sr)
# Find top energy spikes for bass drops / kills
peaks = librosa.util.peak_pick(onset_env, pre_max=10, post_max=10, pre_avg=10, post_avg=10, delta=1.5, wait=20)
drop_times = librosa.frames_to_time(peaks, sr=sr).tolist()

print(json.dumps({"bpm": float(tempo[0]), "beats": beat_times, "drops": drop_times}))
