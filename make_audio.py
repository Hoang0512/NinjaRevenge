"""Tao am thanh va nhac nen cho Ninja Bao Thu bang tong hop (numpy) - khong can file ngoai.

Chay:  python make_audio.py          -> tao cac file .wav trong assets/audio/
       python make_audio.py --force  -> tao lai tat ca
Game cung tu goi generate_all() neu thieu file, nen khong bat buoc phai chay tay.
Muon dung am thanh rieng: chep file .wav cung ten vao assets/audio/sfx hoac assets/audio/music.
"""
import os
import random
import sys
import wave

import numpy as np

SR = 22050
_RNG = np.random.default_rng(7)

# Cac thang am kieu Nhat (so nua cung tu chu am).
HIRAJOSHI = (0, 2, 3, 7, 8)
INSEN = (0, 1, 5, 7, 10)
YO = (0, 2, 5, 7, 9)


# --------------------------------------------------------------- nen tang
def _t(n):
    return np.arange(n) / SR


def _noise(n):
    return _RNG.uniform(-1.0, 1.0, n)


def _lowpass(x, k):
    if k <= 1:
        return x
    return np.convolve(x, np.ones(k) / k, mode="same")


def _highpass(x, k):
    return x - _lowpass(x, k)


def _decay(n, rate):
    return np.exp(-_t(n) * rate)


def _sweep(f0, f1, n):
    """Song sin doi tan so theo ham mu tu f0 den f1."""
    t = _t(n)
    freq = f0 * (f1 / f0) ** (t / max(t[-1], 1e-6))
    return np.sin(2 * np.pi * np.cumsum(freq) / SR)


def _fade(x, attack=0.004, release=0.012):
    x = x.copy()
    a = min(len(x), max(1, int(attack * SR)))
    r = min(len(x), max(1, int(release * SR)))
    x[:a] *= np.linspace(0, 1, a)
    x[-r:] *= np.linspace(1, 0, r)
    return x


def _norm(x, peak=0.9):
    m = float(np.max(np.abs(x))) or 1.0
    return x / m * peak


def _freq(midi):
    return 440.0 * 2 ** ((midi - 69) / 12.0)


def _add(buf, start, sig, gain=1.0):
    """Cong sig vao buf tai vi tri start; phan thua quay vong ve dau de nhac lap lien mach."""
    n = len(buf)
    start %= n
    end = start + len(sig)
    if end <= n:
        buf[start:end] += sig * gain
    else:
        k = n - start
        buf[start:] += sig[:k] * gain
        rest = sig[k:] * gain
        buf[:len(rest)] += rest


# --------------------------------------------------------------- nhac cu
def _pluck(freq, dur, bright=1.0):
    """Tieng dan koto / shamisen: cac hoa am tat dan, hoa am cao tat nhanh hon."""
    n = int(dur * SR)
    t = _t(n)
    sig = np.zeros(n)
    for k in range(1, 8):
        amp = 1.0 / k ** 1.3
        sig += amp * np.sin(2 * np.pi * freq * k * (1 + 0.0007 * k * k) * t) * np.exp(-t * (2.2 + 1.1 * k / bright))
    sig += _lowpass(_noise(n), 3) * np.exp(-t * 220) * 0.12
    return _fade(sig, 0.002, 0.02)


def _bell(freq, dur):
    """Chuong gio / chuong tuyet: cac thanh phan khong hai hoa."""
    n = int(dur * SR)
    t = _t(n)
    sig = np.zeros(n)
    for ratio, amp, dec in ((1, 1.0, 2.6), (2.0, 0.5, 3.8), (2.76, 0.35, 5.0), (5.4, 0.2, 8.0), (8.93, 0.1, 11.0)):
        sig += amp * np.sin(2 * np.pi * freq * ratio * t) * np.exp(-t * dec)
    return _fade(sig, 0.002, 0.03)


def _pad(freq, dur):
    """Nen am dai (giong sao truc): vai song sin lech nhe + rung nhe."""
    n = int(dur * SR)
    t = _t(n)
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t)
    sig = np.zeros(n)
    for detune in (-1.2, 0.0, 1.3):
        sig += np.sin(2 * np.pi * (freq + detune) * vib * t)
    sig += 0.35 * np.sin(2 * np.pi * freq * 2 * vib * t)
    sig += 0.04 * _lowpass(_noise(n), 6)
    env = np.minimum(1.0, t / 0.7) * np.minimum(1.0, np.maximum(0.0, (dur - t) / 0.9))
    return sig * env / 3.5


def _taiko(pitch=62.0, dur=0.5):
    n = int(dur * SR)
    body = _sweep(pitch * 2.4, pitch, n) * _decay(n, 8.5)
    skin = _lowpass(_noise(n), 3) * _decay(n, 45) * 0.45
    return _fade(body + skin, 0.001, 0.02)


def _hat():
    n = int(0.06 * SR)
    return _fade(_highpass(_noise(n), 4) * _decay(n, 75), 0.001, 0.01)


def _env(n, attack, release, sustain=1.0, decay=0.0):
    """Bao am: nay nhanh, tat nhe, co the giam dan theo decay (1/giay)."""
    t = _t(n)
    e = np.minimum(1.0, t / max(attack, 1e-4)) * np.exp(-t * decay)
    e *= np.minimum(1.0, np.maximum(0.0, (n / SR - t) / max(release, 1e-4)))
    return e * sustain


def _phase(freq, n, vib=0.0, vib_rate=5.4, vib_delay=0.0):
    t = _t(n)
    depth = vib * np.minimum(1.0, np.maximum(0.0, t - vib_delay) / 0.3)
    f = freq * (1.0 + depth * np.sin(2 * np.pi * vib_rate * t))
    return 2 * np.pi * np.cumsum(f) / SR


def _brass(freq, dur):
    """Ken dong hung trang: nhieu hoa am, hoa am cao den cham hon mot chut (am sang len)."""
    n = int(dur * SR)
    t = _t(n)
    ph = _phase(freq, n, vib=0.003, vib_delay=0.15)
    sig = np.zeros(n)
    for k in range(1, 11):
        sig += (1.0 / k ** 0.9) * np.sin(ph * k) * (1.0 - np.exp(-t * (26.0 / k + 6.0)))
    return sig * _env(n, 0.03, 0.09, 0.55, 0.25)


def _flute(freq, dur):
    """Sao truc: am tron, rung nhe, co chut hoi tho."""
    n = int(dur * SR)
    ph = _phase(freq, n, vib=0.006, vib_rate=5.3, vib_delay=0.2)
    sig = np.sin(ph) + 0.28 * np.sin(2 * ph) + 0.08 * np.sin(3 * ph)
    sig += _lowpass(_noise(n), 4) * 0.05
    return sig * _env(n, 0.06, 0.12, 0.6)


def _strings(freq, dur):
    """Dan day nen: ba giong lech nhe, nay cham, am dai."""
    n = int(dur * SR)
    sig = np.zeros(n)
    for detune in (0.992, 1.0, 1.008):
        ph = _phase(freq * detune, n, vib=0.002, vib_rate=5.0)
        for k in range(1, 6):
            sig += np.sin(ph * k) / k ** 1.2
    return sig * _env(n, 0.22, 0.35, 0.16)


def _bass(freq, dur):
    n = int(dur * SR)
    ph = _phase(freq, n)
    sig = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.22 * np.sin(3 * ph)
    return sig * _env(n, 0.006, 0.05, 0.55, 2.2)


def _stab(freq, dur):
    """Tieng dong ngan, gon cho nhip dap trong nhac boss."""
    n = int(dur * SR)
    t = _t(n)
    ph = _phase(freq, n)
    sig = np.zeros(n)
    for k in range(1, 8):
        sig += np.sin(ph * k) / k * np.exp(-t * (6 + 5 * k / 3.0))
    return sig * _env(n, 0.004, 0.03, 0.6)


def _snare():
    n = int(0.2 * SR)
    sig = _highpass(_noise(n), 3) * _decay(n, 28) * 0.7 + np.sin(2 * np.pi * 190 * _t(n)) * _decay(n, 38) * 0.4
    return _fade(sig, 0.001, 0.02)


def _cymbal(dur=1.3):
    n = int(dur * SR)
    return _fade(_highpass(_noise(n), 3) * _decay(n, 3.4) * 0.45, 0.002, 0.1)


# --------------------------------------------------------------- hieu ung
def _sfx_shuriken():
    n = int(0.17 * SR)
    swoosh = _lowpass(_highpass(_noise(n), 40), 5) * np.minimum(1, _t(n) / 0.02) * _decay(n, 14) * 0.55
    ring = _sweep(2000, 750, n) * _decay(n, 24) * 0.25
    return _fade(swoosh + ring)


def _sfx_hit():
    n = int(0.15 * SR)
    return _fade(_sweep(230, 90, n) * _decay(n, 28) + _lowpass(_noise(n), 4) * _decay(n, 60) * 0.5)


def _sfx_enemy_die():
    n = int(0.42 * SR)
    return _fade(_sweep(420, 60, n) * _decay(n, 7) * 0.65 + _lowpass(_noise(n), 3) * _decay(n, 16) * 0.4)


def _sfx_hurt():
    n = int(0.3 * SR)
    wave_ = np.tanh(3.0 * _sweep(310, 100, n))
    return _fade(wave_ * _decay(n, 9) * 0.7 + _lowpass(_noise(n), 3) * _decay(n, 40) * 0.3)


def _sfx_block():
    n = int(0.24 * SR)
    t = _t(n)
    sig = np.zeros(n)
    for f, a, d in ((820, 1.0, 18), (1370, 0.7, 24), (2210, 0.5, 32), (3150, 0.3, 40)):
        sig += a * np.sin(2 * np.pi * f * t) * np.exp(-t * d)
    sig += _highpass(_noise(n), 4) * _decay(n, 150) * 0.5
    return _fade(sig, 0.001, 0.02)


def _sfx_heal():
    n = int(0.75 * SR)
    out = np.zeros(n)
    for i, midi in enumerate((72, 76, 79, 84)):
        tone = _bell(_freq(midi), 0.5) * 0.6
        _add(out, int(i * 0.1 * SR), tone)
    return out


def _sfx_dash():
    n = int(0.3 * SR)
    t = _t(n)
    env = np.minimum(1, t / 0.05) * np.exp(-np.maximum(0, t - 0.05) * 9)
    return _fade(_lowpass(_highpass(_noise(n), 60), 3) * env * 0.6 + _sweep(280, 900, n) * env * 0.2)


def _sfx_clone():
    n = int(0.45 * SR)
    puff = _lowpass(_noise(n), 6) * _decay(n, 9) * 0.7
    ping = _sweep(700, 1500, n) * _decay(n, 7) * 0.3
    return _fade(puff + ping, 0.003, 0.03)


def _sfx_fireball():
    n = int(0.6 * SR)
    t = _t(n)
    env = np.minimum(1, t / 0.09) * np.exp(-np.maximum(0, t - 0.09) * 4.5)
    roar = _lowpass(_noise(n), 7) * env * 0.8
    rumble = _sweep(110, 320, n) * env * 0.35
    crackle = (_RNG.random(n) > 0.995) * _noise(n) * env * 0.8
    return _fade(roar + rumble + _lowpass(crackle, 2))


def _sfx_boss_warn():
    out = np.zeros(int(0.62 * SR))
    for i, midi in enumerate((55, 58, 55)):
        n = int(0.14 * SR)
        tone = np.tanh(2.5 * np.sin(2 * np.pi * _freq(midi) * _t(n))) * 0.7
        _add(out, int(i * 0.2 * SR), _fade(tone, 0.004, 0.04))
    return out


def _sfx_boss_skill():
    n = int(0.65 * SR)
    return _fade(_sweep(130, 38, n) * _decay(n, 5) * 0.9 + _lowpass(_noise(n), 8) * _decay(n, 9) * 0.5)


def _sfx_boss_appear():
    n = int(1.7 * SR)
    t = _t(n)
    sig = _sweep(160, 55, n) * _decay(n, 2.2) * 0.5
    for ratio, amp, dec in ((1, 1.0, 1.6), (1.5, 0.6, 2.0), (2.01, 0.5, 2.6), (2.76, 0.35, 3.4), (4.1, 0.2, 5.0)):
        sig += amp * np.sin(2 * np.pi * 65 * ratio * t) * np.exp(-t * dec)
    return _fade(sig, 0.01, 0.1)


def _sfx_boss_die():
    n = int(1.6 * SR)
    return _fade(_lowpass(_noise(n), 9) * _decay(n, 2.6) * 0.8 + _sweep(220, 30, n) * _decay(n, 2.4) * 0.8, 0.003, 0.15)


def _sfx_player_die():
    n = int(1.0 * SR)
    return _fade(_sweep(340, 42, n) * _decay(n, 3) * 0.8 + _lowpass(_noise(n), 5) * _decay(n, 8) * 0.4, 0.003, 0.1)


def _sfx_wave():
    return _taiko(58, 0.55)


def _sfx_enemy_shoot():
    n = int(0.1 * SR)
    return _fade(_sweep(950, 480, n) * _decay(n, 28) * 0.5 + _lowpass(_noise(n), 3) * _decay(n, 60) * 0.2)


def _sfx_menu_move():
    n = int(0.05 * SR)
    return _fade(np.sin(2 * np.pi * 880 * _t(n)) * 0.6, 0.002, 0.02)


def _sfx_menu_select():
    out = np.zeros(int(0.2 * SR))
    for i, f in enumerate((660, 990)):
        n = int(0.09 * SR)
        _add(out, int(i * 0.07 * SR), _fade(np.sin(2 * np.pi * f * _t(n)) * _decay(n, 14), 0.002, 0.02))
    return out


def _sfx_deny():
    n = int(0.14 * SR)
    return _fade(np.sign(np.sin(2 * np.pi * 140 * _t(n))) * _decay(n, 16) * 0.45, 0.002, 0.03)


SFX = {
    "shuriken": (_sfx_shuriken, 0.5), "hit": (_sfx_hit, 0.65), "enemy_die": (_sfx_enemy_die, 0.9),
    "hurt": (_sfx_hurt, 0.9), "block": (_sfx_block, 0.9), "heal": (_sfx_heal, 0.85),
    "dash": (_sfx_dash, 0.85), "clone": (_sfx_clone, 0.85), "fireball": (_sfx_fireball, 0.95),
    "boss_warn": (_sfx_boss_warn, 0.6), "boss_skill": (_sfx_boss_skill, 0.95),
    "boss_appear": (_sfx_boss_appear, 0.95), "boss_die": (_sfx_boss_die, 0.95),
    "player_die": (_sfx_player_die, 0.95), "wave": (_sfx_wave, 0.9), "enemy_shoot": (_sfx_enemy_shoot, 0.4),
    "menu_move": (_sfx_menu_move, 0.4), "menu_select": (_sfx_menu_select, 0.8), "deny": (_sfx_deny, 0.5),
}


# --------------------------------------------------------------- nhac nen
MAJOR = (0, 2, 4, 5, 7, 9, 11)
HARMONIC_MINOR = (0, 2, 3, 5, 7, 8, 11)       # hung trang, kich tinh (kieu "ke thu cuoi")

_LEADS = {"flute": _flute, "brass": _brass, "bell": _bell, "pluck": _pluck}


def _degree_midi(root, scale, d):
    octave, idx = divmod(d, 7)
    return root + 12 * octave + scale[idx]


def _chord_degrees(c):
    return (c, c + 2, c + 4)


def _nearest(target, options):
    return min(options, key=lambda d: (abs(d - target), -d))


def _gen_phrase(rng, chords, rhythms, start, lo, hi, direction, final=None):
    """Tao mot cau nhac 4 nhip: nhip manh bam vao not cua hop am, nhip yeu di theo bac thang."""
    bars = [rhythms[rng.randrange(len(rhythms))] for _ in range(2)]
    plan = [bars[0], bars[1], bars[0], bars[rng.randrange(2)]]      # a b a b' : de nho, co "hook"
    notes, deg = [], start
    for bar_index, pattern in enumerate(plan):
        tones = [t + 7 * o for t in _chord_degrees(chords[bar_index]) for o in range(-2, 3)]
        tones = [t for t in tones if lo <= t <= hi]
        way = direction if bar_index < 2 else -direction
        for k, (slot, length) in enumerate(pattern):
            last = bar_index == 3 and k == len(pattern) - 1
            if last and final is not None:
                deg = _nearest(deg, [d for d in tones if d % 7 in final]) if any(d % 7 in final for d in tones) else deg
            elif slot in (0, 4) and not (bar_index == 0 and k == 0):
                deg = _nearest(deg + way, tones)
            elif bar_index == 0 and k == 0:
                deg = start
            else:
                deg += rng.choice((way, -way, way, -way, 2 * way, -2 * way))
            deg = max(lo, min(hi, deg))
            notes.append((bar_index * 8 + slot, deg, length))
    return notes


def build_music(spec):
    rng = random.Random(spec["seed"])
    step = 60.0 / spec["bpm"] / 2.0                       # nua phach
    bars = 16
    n = int(round(bars * 8 * step * SR))
    buf = np.zeros(n)
    root, scale, prog = spec["root"], spec["scale"], spec["prog"]
    dm = lambda d: _degree_midi(root, scale, d)
    at = lambda s: int(s * step * SR)

    # --- phan chuan bi giai dieu: A, A', B, C moi doan 4 nhip
    lo, hi = spec["range"]
    rhythms = spec["rhythms"]
    cur = lambda sec: prog[sec * 4:(sec + 1) * 4]
    A = _gen_phrase(rng, cur(0), rhythms, spec["start"], lo, hi, +1)
    variant = _gen_phrase(rng, cur(1), rhythms, spec["start"], lo, hi, +1)
    A2 = [x for x in A if x[0] < 24] + [x for x in variant if x[0] >= 24]      # nhu A nhung doi nhip cuoi
    B = _gen_phrase(rng, cur(2), rhythms, min(hi, spec["start"] + 2), lo, hi, +1)
    # Cau cuoi dung tren hop am cuoi (V) de vong lap quay ve nhip dau nghe tu nhien.
    C = _gen_phrase(rng, cur(3), rhythms, spec["start"], lo, hi, -1,
                    final=tuple(d % 7 for d in _chord_degrees(cur(3)[3])))
    sections = [A, A2, B, C]

    for sec, notes in enumerate(sections):
        inst = _LEADS[spec["lead"][sec]]
        for s, deg, ln in notes:
            f = _freq(dm(deg))
            tone = inst(f, ln * step + (0.55 if spec["lead"][sec] in ("bell", "pluck") else 0.12))
            _add(buf, at(sec * 32 + s), tone, spec["lead_gain"])
            if spec.get("double") and sec in (0, 1):
                _add(buf, at(sec * 32 + s), _pluck(f * 2, ln * step + 0.4), spec["double"] * 0.7)

    # --- hop am nen, bass, arpeggio
    arp_pat = spec.get("arp_pat", (0, 1, 2, 1, 3, 2, 1, 2))
    bass_pats = spec["bass_pat"]
    for bar in range(bars):
        c = prog[bar]
        tones = _chord_degrees(c)
        start = at(bar * 8)
        for d in tones:
            _add(buf, start - at(0.4), _strings(_freq(dm(d) - 12), 8 * step + 0.8), spec["pad"] * 0.5)
        if spec.get("arp"):
            chord = list(tones) + [c + 7]
            for i, k in enumerate(arp_pat):
                _add(buf, start + at(i), _pluck(_freq(dm(chord[k] - 7 + 0)), 0.5), spec["arp"] * 0.4)
        pat = bass_pats[bar % len(bass_pats)]
        for i, ch in enumerate(pat):
            if ch == ".":
                continue
            deg = {"r": c, "f": c + 4, "o": c + 7, "t": c + 2}[ch]
            _add(buf, start + at(i), _bass(_freq(dm(deg) - 24), step * (2 if pat[(i + 1) % 8] == "." else 1) + 0.1),
                 spec["bass"] * 0.6)
        if spec.get("stab"):
            for i, ch in enumerate(spec["stab"][bar % len(spec["stab"])]):
                if ch != ".":
                    _add(buf, start + at(i), _stab(_freq(dm(c) - 12 + (12 if ch == "X" else 0)), step * 0.9),
                         spec["stab_gain"] * (1.0 if ch == "X" else 0.7))

    # --- trong, snare, chap cha, doan chuyen
    drums = spec["drums"]
    pitch = max(50.0, min(80.0, _freq(root) * 0.25))
    for bar in range(bars):
        pat = drums[bar % len(drums)]
        for i, ch in enumerate(pat):
            pos = start_at = at(bar * 8 + i)
            g = spec["drum_gain"]
            if ch == "X":
                _add(buf, pos, _taiko(pitch, 0.55), g)
            elif ch == "o":
                _add(buf, pos, _taiko(pitch * 1.8, 0.3), g * 0.6)
            elif ch == "s":
                _add(buf, pos, _snare(), g * 0.55)
            elif ch == "h":
                _add(buf, pos, _hat(), g * 0.5)
            elif ch == "c":
                _add(buf, pos, _cymbal(), g * 0.55)
                _add(buf, pos, _taiko(pitch, 0.55), g)
        if bar % 4 == 3 and spec["fill"]:
            for i, k in enumerate((6, 6.5, 7, 7.5)):
                _add(buf, at(bar * 8 + k), _taiko(pitch * (1.5 + 0.2 * i), 0.25), spec["drum_gain"] * (0.5 + 0.15 * i))
        if bar % 4 == 0 and spec.get("crash"):
            _add(buf, at(bar * 8), _cymbal(1.6), spec["drum_gain"] * 0.5)

    buf = np.tanh(buf / (np.max(np.abs(buf)) * 0.62))      # nen nhe de khong vo tieng khi nhieu lop cung vang
    return _norm(buf, 0.85)


def _jingle_win():
    out = np.zeros(int(5.0 * SR))
    for t0, midi in ((0.0, 62), (0.2, 66), (0.4, 69), (0.6, 74), (1.15, 74)):
        _add(out, int(t0 * SR), _brass(_freq(midi), 0.5 if t0 < 1 else 1.8), 0.55)
    for midi in (62, 66, 69, 74):
        _add(out, int(1.1 * SR), _strings(_freq(midi - 12), 3.4), 0.7)
        _add(out, int(1.1 * SR), _bell(_freq(midi + 12), 2.4), 0.2)
    for t0 in (0.0, 0.2, 0.4, 0.6):
        _add(out, int(t0 * SR), _taiko(62, 0.4), 0.7)
    _add(out, int(1.1 * SR), _taiko(55, 0.9), 1.0)
    _add(out, int(1.1 * SR), _cymbal(2.0), 0.7)
    return _norm(out, 0.85)


def _jingle_gameover():
    out = np.zeros(int(6.0 * SR))
    for t0, midi in ((0.0, 69), (0.7, 67), (1.4, 62), (2.1, 60), (3.0, 57)):
        _add(out, int(t0 * SR), _pluck(_freq(midi), 1.6, 0.7), 0.5)
        _add(out, int(t0 * SR), _bell(_freq(midi - 12), 2.0), 0.25)
    _add(out, int(3.0 * SR), _pad(_freq(45), 3.0), 0.6)
    _add(out, int(3.0 * SR), _pad(_freq(52), 3.0), 0.4)
    _add(out, int(3.0 * SR), _taiko(48, 0.9), 0.9)
    return _norm(out, 0.8)


# Nhip tiet (nua phach) cho giai dieu: (vi tri, do dai) trong 8 o.
_R_HERO = [[(0, 3), (3, 1), (4, 2), (6, 2)], [(0, 2), (2, 2), (4, 3), (7, 1)], [(0, 1), (1, 1), (2, 2), (4, 4)]]
_R_FLOW = [[(0, 2), (2, 1), (3, 1), (4, 2), (6, 2)], [(0, 1), (1, 1), (2, 2), (4, 2), (6, 2)], [(0, 4), (4, 2), (6, 2)]]
_R_DRIVE = [[(0, 1), (1, 1), (2, 1), (3, 1), (4, 2), (6, 2)], [(0, 2), (2, 1), (3, 1), (4, 1), (5, 1), (6, 2)],
            [(0, 3), (3, 1), (4, 3), (7, 1)]]

_PROG_BRIGHT = [0, 4, 5, 3,  0, 4, 5, 3,  3, 0, 4, 5,  3, 4, 0, 4]     # I-V-vi-IV ... (nhac vui, hao hung)
_PROG_WARM = [0, 5, 3, 4,  0, 5, 3, 4,  3, 4, 5, 2,  3, 4, 0, 4]
_PROG_BOSS = [0, 5, 3, 4,  0, 5, 3, 4,  5, 3, 4, 4,  0, 3, 4, 4]      # i-VI-iv-V ... (gap rap, hung vi)

MUSIC_SPECS = {
    # Menu: vui, am ap, mo dau hanh trinh.
    "menu": dict(bpm=104, root=60, scale=MAJOR, mode="major", prog=_PROG_BRIGHT, rhythms=_R_FLOW, range=(2, 11),
                 start=4, lead=["flute", "flute", "pluck", "flute"], lead_gain=0.8, double=0.0, arp=0.5, pad=0.8,
                 bass=0.6, bass_pat=["r...f...", "r...o..."], drums=["X.......", "....o...", "X...o...", "....o.o."],
                 drum_gain=0.35, fill=False, seed=105),
    # Man 1 - Rung tre: huong tuoi sang, tien buoc anh dung.
    "stage_1": dict(bpm=118, root=62, scale=MAJOR, mode="major", prog=_PROG_BRIGHT, rhythms=_R_HERO, range=(2, 11),
                    start=4, lead=["flute", "flute", "brass", "brass"], lead_gain=0.85, double=0.5, arp=0.55, pad=0.8,
                    bass=0.8, bass_pat=["r.r.f.r.", "r.r.o.f."], drums=["X.s.X.s.", "X.s.XoXs", "X.s.X.s.", "XsXsXsXX"],
                    drum_gain=0.6, fill=True, seed=211),
    # Man 2 - Lang tuyet: trong treo, lung linh nhung van hao khi.
    "stage_2": dict(bpm=108, root=67, scale=MAJOR, mode="major", prog=_PROG_WARM, rhythms=_R_FLOW, range=(1, 10),
                    start=4, lead=["bell", "flute", "flute", "bell"], lead_gain=0.85, double=0.4, arp=0.7, pad=1.0,
                    bass=0.65, bass_pat=["r...f...", "r.r.o..."], drums=["X...o.h.", "o...o.h.", "X...o.h.", "o.o.ohoh"],
                    drum_gain=0.45, fill=True, seed=311),
    # Man 3 - Nui lua: ham ho, manh me, tien thang.
    "stage_3": dict(bpm=126, root=64, scale=MAJOR, mode="major", prog=_PROG_BRIGHT, rhythms=_R_DRIVE, range=(3, 12),
                    start=6, lead=["brass", "brass", "brass", "flute"], lead_gain=0.8, double=0.45, arp=0.45, pad=0.9,
                    bass=0.9, bass_pat=["r.rrf.r.", "r.rro.f."], drums=["X.sXX.s.", "X.s.XosX", "X.sXX.sX", "XsXsXXss"],
                    drum_gain=0.75, fill=True, crash=True, seed=411),
    # Boss: gap rap, hung vi - nhip nhanh, dong rit va trong don dap.
    "boss_1": dict(bpm=156, root=62, scale=HARMONIC_MINOR, mode="minor", prog=_PROG_BOSS, rhythms=_R_DRIVE, range=(5, 13),
                   start=9, lead=["brass", "brass", "brass", "brass"], lead_gain=0.9, double=0.35, arp=0.35, pad=1.0,
                   bass=0.9, bass_pat=["rrrrrrrr"], stab="xxXxxxXx".split(), stab_gain=0.5,
                   drums=["XhshXhsh", "XhshXXsh", "XhshXhsh", "XsXsXXss"], drum_gain=0.9, fill=True, crash=True, seed=511),
    "boss_2": dict(bpm=150, root=57, scale=HARMONIC_MINOR, mode="minor", prog=_PROG_BOSS, rhythms=_R_DRIVE, range=(5, 13),
                   start=9, lead=["brass", "bell", "brass", "brass"], lead_gain=0.9, double=0.4, arp=0.5, pad=1.1,
                   bass=0.9, bass_pat=["rrrrrrrr"], stab="xxXxxxXx".split(), stab_gain=0.5,
                   drums=["XhshXhsh", "XhshXXsh", "XhshXhsh", "XsXsXXss"], drum_gain=0.9, fill=True, crash=True, seed=611),
    "boss_3": dict(bpm=164, root=60, scale=HARMONIC_MINOR, mode="minor", prog=_PROG_BOSS, rhythms=_R_DRIVE, range=(5, 13),
                   start=9, lead=["brass", "brass", "brass", "brass"], lead_gain=1.0, double=0.4, arp=0.3, pad=1.1,
                   bass=1.0, bass_pat=["rrorrorr"], stab="XxXxXxXx".split(), stab_gain=0.6,
                   drums=["XshXXshX", "XshXXXsh", "XshXXshX", "XsXsXXss"], drum_gain=1.0, fill=True, crash=True, seed=711),
    # Ending: am ap, rung rinh, khai hoan.
    "ending": dict(bpm=88, root=60, scale=MAJOR, mode="major", prog=_PROG_WARM, rhythms=_R_FLOW, range=(2, 11),
                   start=4, lead=["flute", "flute", "brass", "flute"], lead_gain=0.85, double=0.4, arp=0.6, pad=1.1,
                   bass=0.6, bass_pat=["r...f...", "r.......", "r...o..."], drums=["X.......", "....o...", "X...o...", "....o.o."],
                   drum_gain=0.35, fill=False, crash=True, seed=811),
}
MUSIC_EXTRA = {"win": _jingle_win, "gameover": _jingle_gameover}
AUDIO_VERSION = 3          # tang so nay khi doi nhac -> game tu tao lai cac bai nhac cu


# --------------------------------------------------------------- ghi file
def _save(path, x):
    data = (np.clip(x, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(data.tobytes())


def expected_files(folder):
    files = [os.path.join(folder, "sfx", f"{name}.wav") for name in SFX]
    files += [os.path.join(folder, "music", f"{name}.wav") for name in list(MUSIC_SPECS) + list(MUSIC_EXTRA)]
    return files


def _version_path(folder):
    return os.path.join(folder, "music", ".version")


def _version_ok(folder):
    try:
        with open(_version_path(folder), "r", encoding="utf-8") as f:
            return f.read().strip() == str(AUDIO_VERSION)
    except OSError:
        return False


def missing_files(folder):
    """Danh sach file can tao lai: file con thieu, hoac nhac cu (khac AUDIO_VERSION)."""
    missing = [p for p in expected_files(folder) if not os.path.isfile(p)]
    if not missing and not _version_ok(folder):
        missing = [os.path.join(folder, "music", "menu.wav")]
    return missing


def generate_all(folder, force=False, verbose=True):
    os.makedirs(os.path.join(folder, "sfx"), exist_ok=True)
    os.makedirs(os.path.join(folder, "music"), exist_ok=True)
    for name, (fn, peak) in SFX.items():
        path = os.path.join(folder, "sfx", f"{name}.wav")
        if force or not os.path.isfile(path):
            _save(path, _norm(fn(), peak))
    stale = not _version_ok(folder)          # nhac phien ban cu -> tao lai toan bo nhac
    for name, spec in MUSIC_SPECS.items():
        path = os.path.join(folder, "music", f"{name}.wav")
        if force or stale or not os.path.isfile(path):
            if verbose:
                print(f"[Audio] Dang tao nhac: {name}")
            _save(path, build_music(spec))
    for name, fn in MUSIC_EXTRA.items():
        path = os.path.join(folder, "music", f"{name}.wav")
        if force or stale or not os.path.isfile(path):
            _save(path, fn())
    with open(_version_path(folder), "w", encoding="utf-8") as f:
        f.write(str(AUDIO_VERSION))
    if verbose:
        print("[Audio] Hoan tat:", folder)


if __name__ == "__main__":
    target = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "audio")
    generate_all(target, force="--force" in sys.argv)
