"""Korean subtitles for the finished film -> out/subtitles_ko.srt"""
import json, os, sys; R = os.path.abspath(os.path.dirname(__file__) + '/..'); sys.path[:0] = [R + '/edit', R + '/audio']; from script import L; from timeline import RATE; from captions import chunks
W = json.load(open(R + '/audio/lines/words.json')); T = []; seen = set()
for o in json.load(open(R + '/edit/cut.json')):
    for a, b, s, k in chunks(o, W, L, RATE):
        if (k, s) not in seen: seen.add((k, s)); T.append([o['t0'] + a, o['t0'] + b, s])
T.sort()
for a, b in zip(T, T[1:]): a[1] = min(a[1], b[0] - .02)
f = lambda t: '%02d:%02d:%02d,%03d' % (t // 3600, t % 3600 // 60, t % 60, round(t % 1 * 1000) % 1000); open(R + '/out/subtitles_ko.srt', 'w').write('\n'.join(f'{i + 1}\n{f(a)} --> {f(b)}\n{s}\n' for i, (a, b, s) in enumerate(T))); print(len(T), 'cues, shortest %.2fs' % min(b - a for a, b, _ in T), 'fastest %.1f chars/s' % max(len(s) / (b - a) for a, b, s in T))
