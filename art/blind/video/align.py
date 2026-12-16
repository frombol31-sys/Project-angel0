"""Выравнивание текста озвучки по паузам (без распознавания речи).

Паузы в аудио (silencedetect) монотонно сопоставляются с границами в тексте
(абзацы, концы предложений, запятые/тире) динамическим программированием:
между соседними сопоставленными точками темп речи (букв/сек) должен быть
близок к среднему, длинные паузы обязаны попасть на границы, абзацы — на паузы.
"""
import math
import re
import subprocess

LETTER = re.compile(r'[0-9A-Za-zА-Яа-яЁё]')


def pauses(f, noise='-35dB', d=0.22):
    err = subprocess.run(f'ffmpeg -hide_banner -i "{f}" -af silencedetect=noise={noise}:d={d} -f null -',
                         shell=True, capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r'silence_start: (-?[0-9.]+)', err)]
    en = [float(x) for x in re.findall(r'silence_end: ([0-9.]+)', err)]
    return list(zip(st, en))


def letters_before(text):
    """cum[i] = число букв в text[:i]."""
    cum = [0]
    for ch in text:
        cum.append(cum[-1] + (1 if LETTER.match(ch) else 0))
    return cum


def boundaries(text, cum):
    """[(позиция_символа_начала_следующего_текста, буквы, штраф_пропуска)]."""
    out = []
    for m in re.finditer(r'(\n\s*\n)|([.!?…]+[»"]?\s+)|([,;:]\s+|\s[—–]\s)', text):
        pos = m.end()
        if pos >= len(text):
            continue
        pen = 6.0 if m.group(1) else (2.0 if m.group(2) else 0.3)
        if out and out[-1][1] == cum[pos]:
            out[-1] = (pos, cum[pos], max(out[-1][2], pen))
        else:
            out.append((pos, cum[pos], pen))
    return out


class Aligner:
    def __init__(self, text, audio, duration):
        self.text = text
        self.cum = letters_before(text)
        P = [p for p in pauses(audio) if p[1] - p[0] > 0]
        lead = P[0][1] if P and P[0][0] <= 0.05 else 0.0
        if P and P[0][0] <= 0.05:
            P = P[1:]
        tail = P[-1][0] if P and P[-1][1] >= duration - 0.05 else duration
        if P and P[-1][1] >= duration - 0.05:
            P = P[:-1]
        self.P = [(lead, lead)] + P + [(tail, tail)]           # виртуальные паузы начала/конца
        B = boundaries(text, self.cum)
        self.B = [(0, 0, 0.0)] + B + [(len(text), self.cum[-1], 0.0)]
        speech = (tail - lead) - sum(e - s for s, e in P)
        self.rate = self.cum[-1] / speech
        self._solve()

    def _solve(self):
        B, P, r = self.B, self.P, self.rate
        nb, npz = len(B), len(P)
        INF = float('inf')
        cost = {(0, 0): 0.0}
        back = {}
        for i in range(nb):
            for j in range(npz):
                c0 = cost.get((i, j))
                if c0 is None:
                    continue
                skipb = 0.0
                for i2 in range(i + 1, min(nb, i + 10)):
                    skipp = 0.0
                    inner = 0.0
                    for j2 in range(j + 1, min(npz, j + 7)):
                        speech = P[j2][0] - P[j][1] - inner
                        dc = B[i2][1] - B[i][1]
                        if speech > 0.05 and dc > 0:
                            c = c0 + 8.0 * math.log(speech * r / dc) ** 2 + skipb + skipp
                            if c < cost.get((i2, j2), INF):
                                cost[(i2, j2)] = c
                                back[(i2, j2)] = (i, j)
                        dur = P[j2][1] - P[j2][0]
                        skipp += 4.0 * dur + 0.3
                        inner += dur
                    skipb += B[i2][2]
        node = (nb - 1, npz - 1)
        assert node in cost, 'alignment failed'
        path = [node]
        while node != (0, 0):
            node = back[node]
            path.append(node)
        self.match = sorted(path)  # [(boundary_idx, pause_idx)]
        self.cost = cost[(nb - 1, npz - 1)]

    def time_of_char(self, pos):
        """Время начала звучания текста с позиции pos (сек от начала части)."""
        c = self.cum[pos]
        m = self.match
        for (ia, ja), (ib, jb) in zip(m, m[1:]):
            ca, cb = self.B[ia][1], self.B[ib][1]
            if ca <= c < cb or (c == cb and ib == len(self.B) - 1):
                if c == ca:
                    return self.P[ja][1]
                # внутри сегмента: учитываем пропущенные паузы (речь идёт только между ними)
                segs, t = [], self.P[ja][1]
                for j in range(ja + 1, jb):
                    segs.append((t, self.P[j][0]))
                    t = self.P[j][1]
                segs.append((t, self.P[jb][0]))
                total = sum(b - a for a, b in segs)
                need = (c - ca) / (cb - ca) * total
                t_est = segs[-1][1]
                for a, b in segs:
                    if need <= b - a:
                        t_est = a + need
                        break
                    need -= b - a
                # фраза начинается сразу после знака препинания -> прилипнуть к ближайшей пропущенной паузе
                if pos > 0 and self.text[pos - 1].isspace() and re.search(r'[.!?…,;:—–»]\s*$', self.text[max(0, pos - 4):pos]):
                    near = [self.P[j][1] for j in range(ja + 1, jb) if abs(self.P[j][1] - t_est) < 0.8]
                    if near:
                        return min(near, key=lambda x: abs(x - t_est))
                return t_est
        return self.P[-1][0]
