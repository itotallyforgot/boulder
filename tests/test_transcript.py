import shutil
import tempfile
import unittest
from pathlib import Path

from test_init import FIX, run_cmd

from boulder import transcript

T = FIX / "transcript"


class TranscriptTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_parse_bom_crlf_dots_and_noise(self):
        cues = transcript.parse_srt((T / "them.srt").read_text(encoding="utf-8"))
        self.assertEqual([round(s, 1) for s, _ in cues], [1.0, 12.5, 80.0])
        self.assertEqual(cues[0][1], "Thanks for joining. Can you hear me?")

    def test_collapse_repeats(self):
        cues = transcript.parse_srt((T / "me.srt").read_text())  # no trailing blank line
        out = transcript.collapse_repeats(cues)
        self.assertEqual(out[-1][1], "Thank you. [repeat collapsed]")
        self.assertEqual(len(out), 5)
        three = [(1, "ok"), (2, "ok"), (3, "ok")]
        self.assertEqual(transcript.collapse_repeats(three), three)

    def test_merge_cli(self):
        out = self.tmp / "t.md"
        code, msg, err = run_cmd(transcript, "transcript", "merge", T / "them.srt", T / "me.srt",
                                 "-o", out, "--them", "Pat")
        self.assertEqual(code, 0, msg + err)
        text = out.read_text()
        self.assertTrue(text.startswith("---\nsources: [them.srt, me.srt]\ngenerated: "))
        body = [l for l in text.split("---\n", 2)[2].split("\n") if l]
        self.assertEqual(body, [
            "**[00:01] Pat:** Thanks for joining. Can you hear me?",
            "**[00:05] Me:** Yes, loud and clear.",
            "**[00:12] Pat:** Great. Tell me about your last close.",
            "**[00:16] Me:** Sure. We closed in eight days. Then we cut it to five.",
            "**[01:05] Me:** And that stuck for a year.",
            "**[01:20] Pat:** What would you change?",
            "**[01:30] Me:** Thank you. [repeat collapsed]",
        ])

    def test_mono_and_hours(self):
        out = self.tmp / "m.md"
        code, _, _ = run_cmd(transcript, "transcript", "merge", "--mono", T / "mono.srt", "-o", out)
        self.assertEqual(code, 0)
        self.assertIn("**[1:02:03] SPEAKER:** Late in a long call. Still talking.", out.read_text())

    def test_usage_errors(self):
        self.assertEqual(run_cmd(transcript, "transcript", "merge", T / "me.srt", "-o", self.tmp / "x")[0], 2)


if __name__ == "__main__":
    unittest.main()
