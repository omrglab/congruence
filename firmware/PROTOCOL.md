# Control protocols

A head listens to three things at once. Priority: **native > sACN > Art-Net > jogging from the web page**. A higher one takes over immediately. A lower one gets the head back
after the higher one has been silent (1 s native, 2.5 s DMX). Within one protocol the first sender keeps the head; a higher sACN priority takes over.
Every takeover opens the laser interlock for at least 0.25 s.

| | Art-Net / sACN | Native (LMP) |
|---|---|---|
| Port | 6454 / 5568 | UDP 7447 |
| Rate | about 44 Hz | up to 1000 packets/s |
| Latency, simulated* | ~34 ms | 28 ms at 60 Hz, 20 at 120, 15 at 240, 12 at 1000 |
| Timestamps | no (arrival times are smoothed) | yes |
| Input | angles, spin | angles, 3D points, timed cues, spin, blocks of samples |
| Feedback | Art-Net poll reply only | telemetry up to 1000 Hz, settings, discovery |

*Command to mirror, simulated motors, 0.3 ms network + 1-2 ms jitter, show software not included. Above ~500 Hz little more is gained: about 9 ms is the
motion filters that keep the belts from ringing. Faster needs shorter filters (`pan_box_ms`, `tilt_box_ms`), which costs residual wobble.

## Laser enable
The network can only *ask*. The head closes its interlock when it is homed, on target, both encoders and the yoke link are alive **and** the current packet says
enable; it opens by itself on any fault, or 1 s after the last command (`cmd_timeout_ms`). Default everywhere is off.
A **stop** (web page, native op 2) holds until the sender turns enable off and on again.
This is not a safety-rated system; the e-stop stays in the loop.

## DMX channels
Mode 2 (default), 18 channels, start = `dmx_address`:

| Ch | Use |
|---|---|
| 1-3 | Pan, coarse / fine / extra fine. -270 to +270 deg, middle (128, 0, 0) = 0 |
| 4-6 | Tilt, same. -180 to +180 deg, 0 = mirror vertical |
| 7 / 8 | Pan / tilt endless spin: 0 and 127-129 = stop, below = one way, above = other. Replaces the position while not stopped |
| 9 | Speed: 0 = full, 255 = 1 % |
| 10 | Control: **200-255 = laser may be on**, 100-109 = home, anything else = off |
| 11-14 | Base ring red, green, blue, dimmer |
| 15-18 | Arm lights red, green, blue, dimmer |

Mode 1, 8 channels: pan 16 bit (1-2), tilt 16 bit (3-4), speed, control, ring white, arm white. 16 bit steps are 0.008 deg pan / 0.0055 tilt: coarser than the
0.005 deg spec, so prefer mode 2. Universes: Art-Net counts from 0, sACN from 1. ArtSync is honoured. Unit 1 at 1, unit 2 at 19 ... 28 heads per universe.

## Native packet
Little-endian. Header, 20 bytes: `"LM"`, version 1, type, session u16 (random per sender start), sequence u16, time u64 (us, any steady clock), delay u16 (us, 0 = head decides), record count, samples per record.
One broadcast packet carries all heads. Unit 255 = all. Angles: int32, 2^24 = one turn, wraps after 256 turns. Points: int32, 0.01 mm. Only types 1, 2, 3 and 8 advance the sequence.

| Type | Records |
|---|---|
| 1 motion | u16 sample spacing (us), u8 space (0 angles, 1 points), u8 0; then per head: unit, flags (1 = enable), samples x (2 or 3 int32), oldest first. Header time = last sample |
| 2 cue | unit, flags, space, 0, a, b, c int32, u64 end time |
| 3 spin | unit, flags, u16 0, pan, tilt int32 (0.001 deg/s) |
| 4 LEDs | unit, zone (0 ring, 1 drive arm, 2 passive arm, 3 all), r, g, b. The head dims a colour that would need more than 2 W (ring) or 0.5 W (each arm) |
| 5 control | unit, op (1 home, 2 stop, 3 identify, 4 save, 5 reboot, 6 telemetry Hz, 7 calibrate pan, 8 calibrate tilt, 9 defaults), u16 arg |
| 6 set / 9 get | unit, key[, f64 value]. Refused while the interlock is closed |
| 7 discover, 8 keep alive | - / unit, flags |

Repeating the last 3 samples in every packet hides lost packets. A packet or frame that is still missing is bridged by coasting for up to 10 ms.
**Design rate: 240 packets/s with a fixed delay of 8 ms** (~17 ms command to mirror, simulated with 2 ms jitter and 1 % of frames dropped). With delay 0 the head measures the packet spacing and jitter and buffers just enough (at least 0.5 ms).

## Web (HTTP, port 80)
GET `/api/status`, `/api/settings`, `/api/heads`; POST `/api/set` (`name=value&...`, all or nothing), `/api/do` (`op=stop|identify|home|calpan|caltilt|save|reboot|defaults` or `op=jog&pan=..&tilt=..`).
POST needs the header `X-LM: 1`. Requests from pages that did not come from a head in the same subnet are refused.

Exact layouts: `core/proto.h`; working sender: `tools/lmp.py`.
