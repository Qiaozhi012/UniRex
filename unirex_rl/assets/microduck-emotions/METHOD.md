# How these emotions were made, and how to make a new one

**The rule that guided everything: sound is paramount.** An emotion is a motion plus a sound designed together,
synchronized beat by beat, and the beak opens with the sound. A motion without its sound reads as a glitch; a sound
without its beat reads as a radio.

## What an emotion is (three kinds of motion)

1. **A program**: head deltas, body pose and mouth as a pure function of time on top of the shipped standing /
   walking policy (sad, curious, yes, no, angry, excited, laugh, ...). The balance policy keeps the duck up; the
   program only offsets the head and the body command.
2. **A policy**: a trained network started as a skill (sit, ground pick, kicks, roulade).
3. **A combination**: a skill plus a program on top while the skill's policy holds the pose (devastated = sit, then a
   head program; play dead = sit, then scripted joint targets with the head servos limp).

## The loop that worked

1. **Write the beats first**, as a short spec: what happens at which second (the droop starts at 0.6 s, the first sob
   on the head's first extreme, ...). Keep it under eight seconds; the funniest ones are two to three.
2. **Render candidates in simulation** with `tools/lib.py` (MuJoCo + the real policies): several motions x several
   sounds, each as an mp4 with the sound muxed (`tools/combine.py`) and a contact sheet. Measure drift, trunk pitch
   and falls; reject anything that falls or drifts more than a couple of centimetres.
3. **Design the sound on the decided motion**, not before: glides and slides that follow the head (a coo descending
   with the droop, a sob on each extreme), no brutal transitions. `tools/quack.py` is the robot's own voice
   (personality seed 4145077059): use its contours so the emotion sounds like *this* duck. Bank sounds (the robot's
   built-in chirps and alarms) are fine raw material.
4. **The beak follows the sound**: derive `mouth` from the wav's envelope (or a table of syllables), never animate it by hand.
5. **Audition as a page of videos with sound**, side by side, and pick. Then a second round with the pick's variants
   (one extreme each way) before shipping.
6. **Ship to the robot and watch it**: the sim has no servo backlash and no current limits. Two things it never
   showed: the head's mass forward makes the walking policy step forward (halve the depth), and bow pulses can
   make it step too. Sounds needed to be about 20 % quieter than in the sim.

## Format conventions

- Keyframes at 30 fps, `t` from the trigger; head deltas in radians on top of the policy (pitch negative = beak up).
- Robot sounds: 48 kHz mono wav, peak -3 dBFS, trimmed so the first beat lands on the button press.
- Names: `<motion>__<sound>` during design, one plain name (`yes`, `play_dead`) once decided.

## Where the full story is

The workshop repo `microduck_emotions` keeps every candidate, every rejected take and the reason, the day-by-day
log, and the runtime patch; ask Rémi for access. This dataset is the conclusion.
