import unittest
from tatoeba_rc3_tsv import split_tsv,native_users,audio_rows
class TestTsv(unittest.TestCase):
    def test_optional_details_and_unicode(self):
        rows=split_tsv("cmn\t5\tone\ttext\u2028more\ncmn\t5\ttwo\ncmn\t4\tthree\t\ncmn\t5\tfour\t\r\n")
        self.assertEqual(len(rows),4)
        self.assertEqual(native_users(rows)[0],{"one","two","four"})
    def test_unknown_and_conflicting_levels(self):
        rows=split_tsv("cmn\t5\tone\t\ncmn\t4\tone\t\ncmn\t5\ttwo\t\ncmn\t\\N\ttwo\t\neng\t5\tthree\t\ncmn\t5\t\\N\t\ncmn\t5\n")
        self.assertEqual(native_users(rows)[0],set())
    def test_audio_conflicts_and_missing_license_field(self):
        rows=split_tsv("1\t2\tone\tCC BY 4.0\t\n1\t2\tone\tCC BY-NC 4.0\t\n3\t4\ttwo\tCC BY 4.0\t\n5\t6\tthree\n")
        self.assertEqual(audio_rows(rows)[0],[("3","4","two","CC BY 4.0","")])
if __name__=="__main__":unittest.main()
