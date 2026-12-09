"""Replay a D211 touch capture through the D21 tap-onset check of apple_z2.

The pressure sequences are the 0x44 records of BLTs-Ice's bare-glass capture
on a D211 (orchard#576, 2026-12-08, 60 frames/s): one list per contact, from
its first frame to the frame before it lifted. Firm taps are cut to their
first 8 frames.
"""
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

import kernel_source

DRIVER = 'drivers/input/touchscreen/apple_z2_d21.h'

LIGHT = [
    [0, 0, 1, 2, 3, 3, 3, 0],
    [0, 4, 11, 17, 20, 18, 12, 6, 0],
    [0, 3, 9, 16, 22, 24, 21, 14, 0],
    [0, 1, 4, 8, 12, 13, 13, 11, 8, 0],
    [0, 1, 3, 6, 8, 10, 10, 10, 8, 6, 0],
    [0, 3, 8, 14, 18, 20, 19, 15, 9, 0],
    [0, 2, 8, 14, 20, 21, 19, 13, 0],
    [0, 0, 1, 2, 4, 5, 5, 4, 3, 0],
    [0, 1, 2, 4, 6, 7, 7, 7, 5, 4, 0],
    [0, 2, 3, 4, 6, 6, 6, 4, 2, 0, 0, 0],
    [0, 3, 11, 20, 29, 34, 35, 34, 30, 25, 18, 12, 6, 0],
    [0, 0, 1, 2, 3, 4, 5, 5, 5, 5, 4, 0],
]
NORMAL = [
    [0, 3, 6, 10, 14, 17, 19, 20, 20, 18, 15, 12, 0],
    [4, 10, 15, 18, 18, 16, 12, 7, 2, 0, 0],
    [0, 18, 38, 64, 89, 108, 116, 113, 98, 75, 49, 0],
    [0, 13, 27, 42, 56, 65, 68, 66, 57, 44, 28, 0],
    [0, 4, 10, 18, 27, 36, 41, 44, 43, 38, 30, 0],
    [3, 7, 13, 19, 25, 28, 29, 27, 22, 16, 0],
    [5, 18, 32, 43, 48, 45, 37, 28, 16, 5, 0],
    [0, 19, 50, 83, 108, 119, 116, 104, 86, 64, 0],
    [2, 24, 45, 64, 75, 75, 65, 51, 33, 17, 0],
    [3, 8, 14, 20, 23, 22, 19, 14, 0],
    [0, 4, 8, 14, 20, 24, 26, 25, 22, 17, 0],
    [1, 16, 26, 36, 40, 38, 31, 24, 15, 8, 3, 0],
    [0, 4, 21, 42, 63, 82, 96, 105, 110, 107, 93, 69, 0],
    [0, 9, 22, 35, 47, 56, 60, 61, 56, 46, 33, 19, 0],
    [0, 4, 7, 10, 11, 10, 8, 5, 1, 0, 0, 0],
    [0, 3, 7, 13, 19, 24, 27, 28, 27, 24, 20, 15, 0],
    [0, 1, 3, 6, 10, 13, 16, 17, 17, 15, 12, 0],
    [4, 12, 21, 28, 30, 28, 22, 14, 6, 0, 0],
    [0, 16, 34, 53, 65, 71, 70, 69, 63, 50, 0],
    [0, 6, 13, 21, 25, 24, 18, 11, 5, 0],
    [0, 0, 3, 7, 12, 18, 22, 23, 22, 18, 13, 0],
    [0, 3, 6, 11, 15, 18, 19, 18, 15, 0],
    [0, 2, 2, 2, 1, 0, 0, 0, 0, 0],
    [0, 18, 33, 48, 55, 53, 44, 33, 21, 0],
    [0, 8, 24, 41, 53, 56, 50, 39, 26, 15, 0],
    [2, 8, 14, 19, 20, 18, 13, 6, 0],
    [0, 3, 8, 12, 16, 17, 16, 13, 10, 0],
    [0, 2, 4, 7, 9, 10, 9, 7, 0],
    [0, 10, 15, 18, 16, 12, 5, 0, 0],
    [0, 8, 30, 52, 66, 70, 65, 53, 40, 25, 0],
    [0, 3, 4, 4, 2, 0, 0, 0, 0],
    [0, 2, 5, 8, 10, 11, 11, 10, 0],
]
FIRM = [
    [0, 8, 16, 26, 35, 45, 54, 63],
    [0, 14, 25, 30, 36, 42, 48, 60],
    [0, 4, 32, 70, 108, 147, 186, 227],
    [0, 15, 45, 84, 127, 177, 232, 296],
    [2, 18, 36, 54, 73, 94, 116, 141],
    [2, 20, 43, 66, 92, 122, 153, 183],
    [0, 2, 20, 48, 79, 119, 166, 217],
    [1, 13, 21, 25, 33, 46, 63, 85],
    [0, 42, 98, 140, 170, 201, 238, 291],
    [0, 15, 55, 97, 137, 181, 233, 294],
    [2, 28, 71, 132, 205, 282, 360, 441],
    [0, 19, 49, 95, 150, 212, 278, 345],
    [0, 11, 29, 53, 79, 107, 138, 169],
    [4, 33, 72, 112, 152, 192, 235, 286],
    [0, 6, 19, 32, 50, 73, 96, 124],
    [0, 26, 56, 90, 126, 163, 209, 270],
    [0, 26, 69, 123, 185, 248, 312, 378],
    [0, 9, 28, 54, 83, 113, 140, 161],
    [1, 28, 88, 150, 218, 295, 375, 451],
]
# The finger resting on the glass for 16.8 s, as (pressure, frames).
REST = [
    (0, 6), (1, 3), (2, 4), (3, 4), (4, 7), (3, 19), (2, 23), (1, 23), (2, 35), (1, 6), (2, 31),
    (1, 32), (0, 5), (1, 86), (2, 9), (1, 29), (0, 6), (1, 4), (0, 5), (1, 22), (0, 21), (1, 2),
    (0, 6), (1, 3), (0, 5), (1, 4), (0, 6), (1, 1), (0, 13), (1, 1), (0, 14), (1, 81), (0, 7),
    (1, 129), (0, 5), (1, 18), (0, 7), (1, 40), (0, 18), (1, 1), (0, 5), (1, 13), (0, 139),
    (1, 26), (0, 24), (1, 3), (0, 11), (1, 1), (0, 22), (1, 2), (0, 16),
]


def resting():
    return [pressure for pressure, frames in REST for _ in range(frames)]


class TapOnset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cc = shutil.which('cc') or shutil.which('clang')
        if cc is None:
            raise unittest.SkipTest('A C compiler is required')
        source = kernel_source.read(DRIVER)
        if 'apple_z2_d21_onset_step(' not in source:
            raise unittest.SkipTest('This kernel has no D21 tap-onset check')
        cls.defaults = {name: int(re.search(rf'^static unsigned int {name} = (\d+);', source, re.M)[1])
                        for name in ('d21_pres_min', 'd21_ramp_min', 'd21_ramp_frames')}
        steps = re.search(r'^#define APPLE_Z2_D21_ONSET_STEPS.*$', source, re.M)[0]
        program = '\n'.join((
            '#include <stdbool.h>', '#include <stdint.h>', '#include <stdio.h>',
            'typedef uint8_t u8; typedef uint16_t u16;', steps,
            kernel_source.function(source, 'struct apple_z2_d21_onset {') + ';',
            kernel_source.function(source, 'static bool apple_z2_d21_onset_step('),
            r'''
int main(int argc, char **argv)
{
    unsigned pres_min, ramp_min, ramp_frames, n, p;
    (void)argc;
    sscanf(argv[1], "%u", &pres_min); sscanf(argv[2], "%u", &ramp_min);
    sscanf(argv[3], "%u", &ramp_frames);
    while (scanf("%u", &n) == 1) {
        struct apple_z2_d21_onset onset = {0};
        while (n--) {
            scanf("%u", &p);
            putchar(apple_z2_d21_onset_step(&onset, p, pres_min, ramp_min, ramp_frames) ? '1' : '0');
        }
        putchar('\n');
    }
    return 0;
}
'''))
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        root = Path(cls.temp.name)
        (root / 'onset.c').write_text(program)
        subprocess.run([cc, '-std=c11', '-Wall', '-Werror', '-o', root / 'onset', root / 'onset.c'], check=True)
        cls.binary = root / 'onset'

    def replay(self, contacts, pres_min=None, ramp_min=None, ramp_frames=None):
        """Per contact, a string with 1 for each frame reported as a touch."""
        settings = [self.defaults['d21_pres_min'] if pres_min is None else pres_min,
                    self.defaults['d21_ramp_min'] if ramp_min is None else ramp_min,
                    self.defaults['d21_ramp_frames'] if ramp_frames is None else ramp_frames]
        data = ''.join(f'{len(c)} {" ".join(map(str, c))}\n' for c in contacts)
        done = subprocess.run([self.binary, *map(str, settings)], input=data, capture_output=True, text=True,
                              check=True, timeout=30)
        return done.stdout.split()

    def accepted(self, contacts, **settings):
        return sum('1' in frames for frames in self.replay(contacts, **settings))

    def test_light_and_normal_taps_register(self):
        self.assertEqual(self.accepted(LIGHT), 9)
        self.assertEqual(self.accepted(NORMAL), 30)
        self.assertEqual(self.accepted(FIRM), len(FIRM))

    def test_the_resting_finger_does_not(self):
        self.assertEqual(self.replay([resting()]), ['0' * len(resting())])

    def test_a_tap_is_accepted_early_and_stays_down(self):
        for frames in self.replay(LIGHT + NORMAL):
            if '1' in frames:
                self.assertLessEqual(frames.index('1'), 4)
                self.assertNotIn('0', frames[frames.index('1'):])

    def test_ramp_min_zero_is_the_level_gate(self):
        self.assertEqual(self.accepted(LIGHT, ramp_min=0), 0)
        self.assertEqual(self.accepted(NORMAL, ramp_min=0), 7)
        self.assertEqual(self.replay([[0, 70, 80, 40, 20]], ramp_min=0), ['01100'])

    def test_rest_band_flicker_is_not_a_tap(self):
        # The D21's resting finger: 12-16 with one-frame flickers to 59, and to 86.
        band = [0, 12, 14, 13, 59, 14, 16, 12, 86, 15, 13, 16, 14, 12]
        self.assertEqual(self.replay([band]), ['00000000100000'])

    def test_a_rise_after_the_onset_window_is_not_a_tap(self):
        late = [0] * 10 + [5, 12, 20, 30, 20]
        self.assertEqual(self.replay([late]), ['0' * len(late)])


if __name__ == '__main__':
    unittest.main()
