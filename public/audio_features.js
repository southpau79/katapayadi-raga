/**
 * Extract pulse rate (BPM & Hz), fundamental pitch (f0), and 12-bin chroma
 * from an uploaded WAV/audio File using the browser Web Audio API.
 */
export async function extractAudioFeaturesFromFile(file, options = {}) {
  const {
    maxSeconds = 30,
    minHz = 55,
    maxHz = 1000,
    minPulseBpm = 30,
    maxPulseBpm = 360,
    tonicHz = null // optional: pass selectedTonicHz to rotate chroma relative to Sa
  } = options;

  const AudioCtx = window.AudioContext || window.webkitAudioContext;
  const decodeCtx = new AudioCtx();

  try {
    const arrayBuffer = await file.arrayBuffer();
    const decoded = await decodeCtx.decodeAudioData(arrayBuffer);

    const sampleRate = decoded.sampleRate;
    const maxSamples = Math.min(decoded.length, Math.floor(sampleRate * maxSeconds));
    const mono = mixToMono(decoded, maxSamples);

    // 1. Pulse rate (envelope autocorrelation + dominant pulsar/cadence Hz)
    const pulse = estimatePulseRate(mono, sampleRate, minPulseBpm, maxPulseBpm);

    // 2. Pitch (f0) from the highest-energy window
    const pitch = estimatePitchAutocorrelation(mono, sampleRate, minHz, maxHz);

    // 3. 12-bin chroma (folded pitch-class energy, optionally Sa-aligned)
    const chroma = computeChroma12(mono, sampleRate, tonicHz);

    return {
      sampleRate,
      durationSec: Number((maxSamples / sampleRate).toFixed(2)),
      pitchHz: pitch.hz,
      pitchConfidence: pitch.confidence,
      pulseBpm: pulse.bpm,
      pulseHz: pulse.hz,
      pulseConfidence: pulse.confidence,
      chroma // Float32Array(12): index 0 = Sa (or C if tonicHz is null)
    };
  } finally {
    await decodeCtx.close().catch(() => {});
  }
}

function mixToMono(audioBuffer, length) {
  const channels = audioBuffer.numberOfChannels;
  const mono = new Float32Array(length);

  for (let ch = 0; ch < channels; ch++) {
    const data = audioBuffer.getChannelData(ch);
    for (let i = 0; i < length; i++) {
      mono[i] += data[i] / channels;
    }
  }

  // Peak normalize with safety guard for silence
  let peak = 0;
  for (let i = 0; i < length; i++) {
    const abs = Math.abs(mono[i]);
    if (abs > peak) peak = abs;
  }
  if (peak > 1e-6) {
    const inv = 1 / peak;
    for (let i = 0; i < length; i++) mono[i] *= inv;
  }
  return mono;
}

function estimatePulseRate(samples, sampleRate, minBpm, maxBpm) {
  const envRate = 200; // 5 ms envelope hop
  const hop = Math.max(1, Math.round(sampleRate / envRate));
  const envLen = Math.floor(samples.length / hop);
  if (envLen < envRate * 2) {
    return { bpm: 0, hz: 0, confidence: 0 };
  }

  // Half-wave rectified energy envelope + simple first-order smoothing
  const env = new Float32Array(envLen);
  let smooth = 0;
  const alpha = 0.25;
  for (let i = 0; i < envLen; i++) {
    let sumSq = 0;
    const start = i * hop;
    const end = Math.min(samples.length, start + hop);
    for (let j = start; j < end; j++) {
      const s = samples[j];
      sumSq += s * s;
    }
    const rms = Math.sqrt(sumSq / Math.max(1, end - start));
    smooth = alpha * rms + (1 - alpha) * smooth;
    env[i] = smooth;
  }

  // Subtract mean to suppress DC / constant drone
  let mean = 0;
  for (let i = 0; i < envLen; i++) mean += env[i];
  mean /= envLen;
  for (let i = 0; i < envLen; i++) env[i] -= mean;

  const minLag = Math.max(1, Math.floor((envRate * 60) / maxBpm));
  const maxLag = Math.min(envLen - 2, Math.ceil((envRate * 60) / minBpm));

  let bestLag = -1;
  let bestScore = -Infinity;
  let energy = 0;
  for (let i = 0; i < envLen; i++) energy += env[i] * env[i];
  if (energy < 1e-9) return { bpm: 0, hz: 0, confidence: 0 };

  for (let lag = minLag; lag <= maxLag; lag++) {
    let num = 0;
    for (let i = 0; i < envLen - lag; i++) {
      num += env[i] * env[i + lag];
    }
    const score = num / energy;
    if (score > bestScore) {
      bestScore = score;
      bestLag = lag;
    }
  }

  if (bestLag <= 0) return { bpm: 0, hz: 0, confidence: 0 };

  const periodSec = bestLag / envRate;
  const hz = 1 / periodSec;
  const bpm = hz * 60;
  return {
    bpm: Number(bpm.toFixed(2)),
    hz: Number(hz.toFixed(3)),
    confidence: Number(Math.max(0, Math.min(1, bestScore)).toFixed(3))
  };
}

function estimatePitchAutocorrelation(samples, sampleRate, minHz, maxHz) {
  const frameSize = 2048;
  if (samples.length < frameSize) {
    return { hz: null, confidence: 0 };
  }

  // Pick the highest-RMS frame so leading silence does not skew f0
  let bestStart = 0;
  let bestRms = -1;
  const step = frameSize / 2;
  for (let start = 0; start + frameSize <= samples.length; start += step) {
    let acc = 0;
    for (let i = 0; i < frameSize; i += 4) {
      const v = samples[start + i];
      acc += v * v;
    }
    if (acc > bestRms) {
      bestRms = acc;
      bestStart = start;
    }
  }

  // Hann-windowed frame
  const frame = new Float32Array(frameSize);
  for (let i = 0; i < frameSize; i++) {
    const w = 0.5 * (1 - Math.cos((2 * Math.PI * i) / (frameSize - 1)));
    frame[i] = samples[bestStart + i] * w;
  }

  const minLag = Math.max(1, Math.floor(sampleRate / maxHz));
  const maxLag = Math.min(frameSize - 2, Math.ceil(sampleRate / minHz));

  let bestLag = -1;
  let bestCorr = -1;

  for (let lag = minLag; lag <= maxLag; lag++) {
    let num = 0;
    let denA = 0;
    let denB = 0;
    for (let i = 0; i < frameSize - lag; i++) {
      const a = frame[i];
      const b = frame[i + lag];
      num += a * b;
      denA += a * a;
      denB += b * b;
    }
    const denom = Math.sqrt(denA * denB);
    const corr = denom > 1e-9 ? num / denom : 0;
    if (corr > bestCorr) {
      bestCorr = corr;
      bestLag = lag;
    }
  }

  if (bestLag <= 0 || bestCorr < 0.25) {
    return { hz: null, confidence: Number(Math.max(0, bestCorr).toFixed(3)) };
  }

  return {
    hz: Number((sampleRate / bestLag).toFixed(2)),
    confidence: Number(bestCorr.toFixed(3))
  };
}

function computeChroma12(samples, sampleRate, tonicHz = null) {
  const chroma = new Float32Array(12);
  const frameSize = Math.min(samples.length, 4096);
  if (frameSize < 256) return chroma;

  // Center analysis window
  const offset = Math.max(0, Math.floor((samples.length - frameSize) / 2));
  const nyquist = sampleRate * 0.5;

  // MIDI 36 (C2) to 96 (C7) folded into 12 semitone bins
  for (let midi = 36; midi <= 96; midi++) {
    const freq = 440 * Math.pow(2, (midi - 69) / 12);
    if (freq >= nyquist) continue;

    const power = goertzelPower(samples, offset, frameSize, sampleRate, freq);
    let bin = ((midi % 12) + 12) % 12;

    if (tonicHz && tonicHz > 0) {
      const tonicMidi = 69 + 12 * Math.log2(tonicHz / 440);
      bin = (((Math.round(midi - tonicMidi)) % 12) + 12) % 12;
    }

    chroma[bin] += power;
  }

  let maxVal = 0;
  for (let i = 0; i < 12; i++) {
    if (chroma[i] > maxVal) maxVal = chroma[i];
  }
  if (maxVal > 1e-12) {
    for (let i = 0; i < 12; i++) chroma[i] /= maxVal;
  }

  return chroma;
}

function goertzelPower(samples, offset, length, sampleRate, targetFreq) {
  const omega = (2 * Math.PI * targetFreq) / sampleRate;
  const coeff = 2 * Math.cos(omega);
  let s0 = 0;
  let s1 = 0;
  let s2 = 0;

  for (let i = 0; i < length; i++) {
    const w = 0.5 * (1 - Math.cos((2 * Math.PI * i) / (length - 1)));
    s0 = samples[offset + i] * w + coeff * s1 - s2;
    s2 = s1;
    s1 = s0;
  }
  return s1 * s1 + s2 * s2 - coeff * s1 * s2;
}

// ... end of extractAudioFeaturesFromFile & helpers in public/audio_features.js ...

export function matchMelakartaFromChroma(chroma, getRagaDetails) {
  let best = { ragaNumber: 1, score: -Infinity };

  for (let num = 1; num <= 72; num++) {
    const raga = getRagaDetails(num);
    const activeBins = new Set(raga.semitones.map(s => ((s % 12) + 12) % 12));

    let inScale = 0;
    let outScale = 0;
    for (let b = 0; b < 12; b++) {
      if (activeBins.has(b)) inScale += chroma[b];
      else outScale += chroma[b];
    }

    const score = inScale - 0.5 * outScale;
    if (score > best.score) {
      best = { ragaNumber: num, score: Number(score.toFixed(4)) };
    }
  }
  return best;
}
