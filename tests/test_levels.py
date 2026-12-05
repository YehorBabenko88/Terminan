import unittest
from terminan import levels, data

class LevelTests(unittest.TestCase):
    def test_no_local_level_computation(self):
        with self.assertRaises(data.SourceUnavailable): levels.untouched_levels([], "1h", 0)
        with self.assertRaises(data.SourceUnavailable): levels.merge_levels({}, 0)
