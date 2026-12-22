# Interviews

Prep before every round, debrief within 24 hours after, and carry every fact you stated back into the canon.

## Recording and consent (read this first)

This isn't legal advice. Recording laws vary by country, state, and province. Many places require consent from every party on the call, not just you. Some employers forbid recording interviews outright, whatever the law says.

The safe habit:

- Ask at the start, on the record: "Mind if I record this for my own notes? It stays private." Get a clear yes.
- If they say no, or hesitate, don't record. Take notes instead. Don't argue.
- If their platform records by default (some interview tools do), you can ask what happens to it, but that recording is theirs, not yours.
- Never share a recording or transcript. It contains someone else's voice and words.

## Prep

Copy `interview-prep/TEMPLATE-round-prep.md` into `applications/<slug>/` and name it for the round, for example `round-2-hiring-manager.md`. Fill:

- **Frontmatter:** application, round, interviewer, date, job description link, where (video link or address), recording consent status.
- **The JD and what it actually asks:** the three or four things the role exists to do, in your words.
- **Read on the fit:** where you're strong, where you're thin, and how you'll address the thin parts.
- **Interviewer lane:** what this person cares about, based on their role and anything they've published.
- **Landmines:** questions you don't want, and your honest answer to each.
- **Stories for this round:** pick from `stories/star-bank.md` by accomplishment key. Use `panel-ready` stories where you can.
- **Questions to ask.**
- **Logistics.**
- **GUARDRAILS:** every claim you may make in this round, each with its source in the canon or bank. If it isn't here, don't say it.

## Capture setup

Goal: you on the left audio channel, them on the right. Separate channels make transcripts far more accurate and let `boulder transcript merge` label who said what.

**macOS**

- **Audio Hijack** (paid, Rogue Amoeba): one session with your mic panned left and the meeting app's output panned right, recorded to a single stereo file.
- **OBS Studio** (free): add your mic and desktop audio as separate sources on separate audio tracks, record, then combine to stereo with ffmpeg (below). On macOS, capturing app audio in OBS depends on your macOS and OBS versions; check the OBS docs.

**Windows and Linux**

- **OBS Studio** (free): in Settings, Output, Recording, enable two audio tracks. Put Mic/Aux on track 1 and Desktop Audio on track 2. Record to `.mkv`. Then build a stereo file with you left and them right:

  ```sh
  ffmpeg -i interview.mkv -filter_complex "[0:a:0][0:a:1]amerge=inputs=2,pan=stereo|c0=c0|c1=c2[a]" -map "[a]" interview-stereo.wav
  ```

  This assumes both OBS tracks are stereo (the usual case), so channel 0 is you and channel 2 is them. If a track is mono, adjust the `pan` mapping; `ffprobe interview.mkv` shows what you have.

**Avoid these, they cost people recordings:**

- Combined or aggregate virtual audio devices. They break the moment your output device changes or a Bluetooth headset connects or drops.
- Bluetooth audio. Use wired headphones and a wired or built-in mic.
- Joining from two devices at once (say, laptop and phone). You'll get echo and a corrupted capture.

Do a 30-second test call with a friend before your first real one.

**Keep raw audio outside the vault.** Audio files are big and sensitive. Store them in a separate folder (for example `~/interview-audio/`) that doesn't sync anywhere public. Only the transcript goes in the vault.

## Transcription

Boulder's `scripts/transcribe.sh` splits the stereo file into two channels with ffmpeg, runs whisper.cpp on each, and merges the results into a speaker-labeled Markdown transcript:

```sh
scripts/transcribe.sh ~/interview-audio/acme-round-2.wav
```

It writes `transcript.md` (plus the per-channel WAV and SRT files) into `acme-round-2-transcript/` next to the recording. Pass a second argument to pick another output folder. A mono recording becomes one unlabeled speaker.

Then copy only the transcript into your vault yourself, for example to `applications/acme-senior-accountant/transcripts/round-2.md`. Leave the audio, WAV, and SRT files outside the vault.

Install steps for ffmpeg, whisper.cpp, and a model are in [getting-started.md](getting-started.md#7-check-your-setup). The script reads the model from `WHISPER_MODEL`, or `~/.local/share/whisper-models/ggml-medium.en.bin` by default.

**Windows:** there's no bash, so either run the script inside WSL, or run its steps by hand in PowerShell:

```powershell
ffmpeg -i interview.wav -af "pan=mono|c0=c0" -ar 16000 -ac 1 me.wav
ffmpeg -i interview.wav -af "pan=mono|c0=c1" -ar 16000 -ac 1 them.wav
whisper-cli -m C:\models\ggml-medium.en.bin -f me.wav -osrt -of me
whisper-cli -m C:\models\ggml-medium.en.bin -f them.wav -osrt -of them
boulder transcript merge them.srt me.srt -o transcript.md
```

Model choice matters. Use `medium.en` at minimum; `large-v3` is better if your machine can run it. Smaller models drop names, numbers, and negations, which are the parts you need. Don't pass a long `--prompt` to whisper: long prompts make it hallucinate or repeat text.

Prefer an app? MacWhisper or any Whisper-based app works. Transcribe each channel separately so you keep the speaker split.

`boulder doctor` reports whether ffmpeg and whisper.cpp are installed.

## Debrief (within 24 hours)

Copy `interview-prep/TEMPLATE-debrief.md` next to the prep doc. Fill it the same day if you can:

- **What landed.**
- **What wobbled.**
- **Facts stated in the room:**

  ```
  | Claim as voiced | Canon says | Match? | Action |
  |---|---|---|---|
  | "about 5 entities" | 4 US entities (canonical-numbers.txt) | no | say 4 US entities next time |
  | "I led the audit prep" | supported audit prep | no | correct with recruiter if it comes up |
  ```

  Then work the propagation checklist: new true facts go into the canon with a source, overstated ones get a correction plan, story gaps go into `stories/star-bank.md`.
- **New intel:** team, priorities, process, comp signals, next steps.
- **Actions:** with dates.
- **Thank-you status:** sent or not, to whom. Templates are in `networking/outreach-templates.md`. You send it, not the tool.

Then update the tracker with `boulder track`.
