# SC-DSP

[Browse the 41 effects in version 1.4.1](https://timox.github.io/sc-dsp/) · [Compare the five Mix 3 EQs](https://timox.github.io/sc-dsp/#mix3)

[SCMixer 0.2.44](https://github.com/timox/SCMixer/releases/tag/v0.2.44-windows-linux) ships this catalogue. SC-VST integrates it in development builds. The public SC-VST 1.2.4 installers predate the shared presets.

A shared SuperCollider effects dictionary for [SCMixer](https://github.com/timox/SCMixer) and [SC-VST](https://github.com/timox/SC-VST). The two hosts build their own SynthDefs from the same [catalogue](catalog.json). Each application bundles a reviewed snapshot and works offline.

| Origin | Effects | What to listen for |
| --- | --- | --- |
| [GFX](https://github.com/redFrik/GFX/tree/7f7f7cc2660b938cb0cdda4f7f10307035127d19/Modules) | LPF, HPF, RLPF, RHPF | Cutoff, resonance and output level |
| GFX | Soft, Tanh | Asymmetric saturation with level compensation |
| [Sleet](https://github.com/madskjeldgaard/Sleet/tree/a80111a31b993c89542a34d5592b58cc07e14ebe/modules) | DC, Ring, Bitcrush, Shaper | DC removal, ring modulation, quantisation and waveshaping |
| SuperCollider | Band Pass, Notch, Parametric Bell, Low Shelf, High Shelf, Ladder | Bandwidth, boost, attenuation and resonance |
| SuperCollider | Hard Clip, Compressor, Expander | Peak clipping and dynamics around the threshold |
| SuperDirt concepts | Tremolo, Three Formants | Rhythmic attenuation and three weighted resonances |
| Faust | Cubic Drive | Soft saturation with a peak magnitude of 2/3 |
| SuperCollider | Delay, Reverb, Stereo Width | Echo build-up, tail length and side level |
| SuperCollider | Chorus, Phaser, Auto Pan, Frequency Shifter | Modulation depth, notches and inharmonic shifts |
| SuperCollider | Gate, De-esser, Resonz | Threshold behaviour, sibilance reduction and narrow resonance |

[DJ processors](DJ.md) • four-band EQ, multimode filter with LFO, crossfader and headphone branch gains. Digital approximations with documented limits.

[Mix 3](Mix3/) • Five stereo EQs with independent high-pass and low-pass filters, as standalone Faust files and as catalogue entries (`scmixer.mix*`) for SCMixer lanes and portable builds. Download [Ecoute.html](Mix3/Ecoute.html) and open it locally to audition the profiles.

[Low End](LowEnd/) • One stereo Faust processor and six offline-calibrated dynamic profiles. Host integration is not yet included.

[LowEnd Boost Extended](LowEndBoostExtended/) • A distinct stereo Faust bell, 0–36 dB of explicit boost, 20–500 Hz, Q 0.5–4. No automatic gain reduction or clip protection. Historical LowEnd models are not changed.

[Library complements](EFFETS.md) • delay, reverb, chorus, phaser, auto-pan, gate, de-esser, frequency shifter, resonant band-pass and stereo width. One sheet per effect, in French, with called functions, value origins, SuperCollider constraints, design choices and limits.

Start at low volume. GFX filters retain their +3 or +6 dB defaults. Resonance can produce large peaks. Keep cutoff below half the sample rate. The gain floor is −120 dB because both hosts need finite bounds. GFX frequencies use physical Hz and the native host sliders. Sleet DC caps the coefficient below one. Shaper exposes the active range of the original clamp.

## Try it in builds with SC-DSP

- SCMixer • Open **Couloirs → Bibliothèque**, search for SC-DSP, insert an effect and open **Fiche DSP** in the inspector. Each step saves its own formula and parameters.
- SC-VST • Select **Presets**, choose an **SC-DSP -** entry, load it and start SC. The same presets are built into Direct and TimoxVasio SC FX. Duplicate a preset to save edits.

## Contribute an effect

See the [contribution guide in French](CONTRIBUTING.md) for a worked example and the required host changes. A successful export alone does not establish host compatibility.

Use Python 3.10+ and a trusted local checkout. Edit one entry in a copy of the JSON catalogue. Choose a stable lowercase id and a fresh UUID v4. Include the author's name, original licence, source URL pinned to a revision, description, one expression and ordered numeric parameters. Each parameter requires a unique name, finite bounds, default, unit and help. Keep parameter order stable for automation. Bump the catalogue version on changes.

The expression receives audio as `input` and returns one audio channel per incoming channel. Use the common subset accepted by SCMixer’s [formula validator](https://github.com/timox/SCMixer/blob/main/engine/src/sc/variant-formula.js) and SC-VST’s embedded server. Leave buses, node lifetime, bypass and dry/wet to the hosts. SC-VST provides 16 macro slots. Keep functions independent of external buffers and extension classes.

Review contributions before compiling them. SuperCollider source can execute code. Static checks do not sandbox it. The hosts never download or automatically install contributions.

With all three repositories checked out next to each other, run

```sh
python3 test_catalog.py
python3 test_catalog.py --sclang sclang
python3 sync.py --mixer ../SCMixer --vst ../SC-VST
python3 sync.py --check --mixer ../SCMixer --vst ../SC-VST
```

The first command checks the data. The second compiles graphs at widths 1, 2 and 3. The last two write and verify the host snapshots. Run the respective engine and CMake tests, then submit the snapshots with the integration changes. For SCMixer, the existing snapshot keeps SCMixer-owned entries (source `SCMixer` or `SCMixer · …`) and explicit boolean `vst3` admissions for unchanged upstream identities. Upstream data is refreshed from the catalogue; removed upstream entries disappear, new ones require explicit host admission, and identity conflicts abort the sync. Native Faust entries remain in their separate snapshot: SC-DSP refreshes its own sources and preserves reviewed SC-VST imports (explicit repository provenance) without revalidating their DSP or copying them into SC-DSP. The catalogue is a build input. Updates require rebuilding each host.

## Credits and licence

SC-DSP adaptations are distributed under [GPLv3](LICENSE). Thanks to Fredrik Olofsson (GFX 0.3.7, GPL as declared in GFX.quark) and Mads Kjeldgaard (Sleet 0.04, GPLv3). Each catalogue entry links to the original code. The adaptations extract DSP expressions, rename arguments, expand local calculations and document controls. No GUI or Quark installation is required.

Version 1.1.0 adds nine effects built with standard SuperCollider UGens. Tremolo and Three Formants are independent implementations inspired by the ideas behind SuperDirt’s dirt_tremolo and dirt_vowel (GPLv2). Three Formants uses three adjustable filters. Cubic Drive adapts Julius O. Smith III’s Faust ef.cubicnl with zero bias and linear input gain. Its [STK licence](STK-4.3.0.md) accompanies the catalogue. No additional plugins are required.

Version 1.3.0 adds ten effects built with core SuperCollider UGens only. Each one also translates with FaustCollision for portable builds. Chorus and Auto Pan offset their oscillator phase per channel. Stereo Width reads the mean of all channels. The others process each channel identically.

Version 1.4.0 adds the five Mix 3 EQs as catalogue entries, rewritten with SuperCollider B-filters. Their responses match the Faust sources within 0.05 dB (`python3 tests/mix3_render.py`). Like the other entries, they translate with FaustCollision for portable builds. Version 1.4.1 adds the 12 ms smoothing of the Faust sources to their gains, frequencies and bypass fades, with `LagUD.kr` at control rate (SCMixer accepts `LagUD.kr` from the same release).

## Compare the two audio paths

With both integrations checked out alongside this repository, install SCMixer engine dependencies with `npm ci` in its engine directory. On Linux, put `sclang` and `scsynth` on PATH and install NumPy and SciPy. Run `python3 tests/compare.py`. This compiles the SCMixer lane variant and the SC-VST function via their respective production generators. It renders one second of two tones and a DC offset at 48 kHz with 64-frame blocks. Each effect must produce finite, non-silent stereo output and a maximum absolute difference below 0.00001 at the declared defaults. This checks DSP parity before host automation, latency compensation or playback.
