"""Stereo sound design helpers. All processing uses local PCM."""
import numpy as np


def texture(samples, size, rate):
    """Equal-power joins between repeats, with no tail beyond the event."""
    if size <= len(samples):
        return samples[:size]
    overlap = min(len(samples)//4, round(.12*rate))
    if overlap < 2:
        return samples
    phase = np.linspace(0, np.pi/2, overlap, dtype=np.float32)
    step = len(samples)-overlap
    join = samples[-overlap:]*np.cos(phase) + samples[:overlap]*np.sin(phase)
    cycle = np.concatenate((join, samples[overlap:step]))
    out = np.empty(size, dtype=np.float32)
    out[:step] = samples[:step]
    for pos in range(step, size, step):
        out[pos:pos+step] = cycle[:size-pos]
    return out


def spatialize(audio, direction, kind, room, rate, position=None):
    """Place the direct signal and mix short, decorrelated room reflections."""
    end = np.clip(.42*direction if position is None else position, -.85, .85)
    start = -end if kind == 'sweep' else end
    pan = np.linspace(start, end, len(audio), dtype=np.float32)
    stereo = audio[:,None]*np.sqrt(np.column_stack((1-pan, 1+pan)))
    if room and len(audio):
        dry = stereo.copy()
        for channel in range(2):
            for i, delay in enumerate((.013,.023,.036,.049,.067,.082,.105,.131,.162,.198)):
                offset = round((delay + .003*channel)*rate)
                if offset >= len(audio):
                    break
                stereo[offset:,channel] += dry[:-offset,1-channel]*(.09*.76**i)
    return stereo, float(start), float(end)


def impact_body(samples, rate):
    """A short low-frequency layer derived from the current impact."""
    size = min(len(samples), round(.24*rate))
    width = min(size, round(.004*rate))
    if width < 4:
        return np.zeros(size, dtype=np.float32)
    window = np.hanning(width)
    low = np.convolve(samples[:size], window/window.sum(), mode='same')
    return (.32*low*np.linspace(1,0,size)).astype(np.float32)
