import unittest

from tiny_rope_data_structure import Rope


class RopeConstructionTests(unittest.TestCase):
    def test_empty_rope(self):
        r = Rope()
        self.assertEqual(len(r), 0)
        self.assertEqual(str(r), "")
        self.assertFalse(r)
        self.assertEqual(r.height(), 0)

    def test_from_string(self):
        r = Rope("hello")
        self.assertEqual(len(r), 5)
        self.assertEqual(str(r), "hello")
        self.assertTrue(r)
        self.assertEqual(r.height(), 1)

    def test_rejects_non_string(self):
        with self.assertRaises(TypeError):
            Rope(123)  # type: ignore[arg-type]

    def test_repr(self):
        self.assertEqual(repr(Rope("hi")), "Rope('hi')")

    def test_equality_with_rope_and_str(self):
        self.assertEqual(Rope("abc"), Rope("abc"))
        self.assertEqual(Rope("abc"), "abc")
        self.assertNotEqual(Rope("abc"), Rope("abd"))
        self.assertNotEqual(Rope("abc"), 123)

    def test_hash_matches_string(self):
        self.assertEqual(hash(Rope("abc")), hash("abc"))


class RopeIndexTests(unittest.TestCase):
    def test_index_positive(self):
        r = Rope("abcdef")
        self.assertEqual(r.index(0), "a")
        self.assertEqual(r.index(5), "f")

    def test_index_negative(self):
        r = Rope("abcdef")
        self.assertEqual(r.index(-1), "f")
        self.assertEqual(r.index(-6), "a")

    def test_index_out_of_range(self):
        r = Rope("abc")
        with self.assertRaises(IndexError):
            r.index(3)
        with self.assertRaises(IndexError):
            r.index(-4)

    def test_getitem_int_and_slice(self):
        r = Rope("abcdef")
        self.assertEqual(r[2], "c")
        self.assertEqual(str(r[1:4]), "bcd")
        self.assertEqual(str(r[:3]), "abc")
        self.assertEqual(str(r[3:]), "def")
        self.assertEqual(str(r[-2:]), "ef")
        self.assertEqual(str(r[::2]), "ace")
        self.assertEqual(str(r[::-1]), "fedcba")

    def test_getitem_type_error(self):
        r = Rope("abc")
        with self.assertRaises(TypeError):
            r["x"]  # type: ignore[index]

    def test_iteration(self):
        r = Rope("abc")
        self.assertEqual(list(r), ["a", "b", "c"])


class RopeMutationTests(unittest.TestCase):
    def test_insert_at_start(self):
        r = Rope("world").insert(0, "hello ")
        self.assertEqual(str(r), "hello world")

    def test_insert_at_end(self):
        r = Rope("hello").insert(5, " world")
        self.assertEqual(str(r), "hello world")

    def test_insert_in_middle(self):
        r = Rope("helloworld").insert(5, ", ")
        self.assertEqual(str(r), "hello, world")

    def test_insert_negative_and_clamped(self):
        r = Rope("abc")
        self.assertEqual(str(r.insert(-1, "X")), "abXc")
        self.assertEqual(str(r.insert(100, "Z")), "abcZ")
        self.assertEqual(str(r.insert(-100, "Y")), "Yabc")

    def test_insert_empty_is_identity(self):
        r = Rope("abc")
        self.assertIs(r.insert(1, ""), r)

    def test_insert_rejects_non_string(self):
        r = Rope("abc")
        with self.assertRaises(TypeError):
            r.insert(1, 5)  # type: ignore[arg-type]

    def test_delete_middle(self):
        r = Rope("hello, world").delete(5, 7)
        self.assertEqual(str(r), "helloworld")

    def test_delete_bounds(self):
        r = Rope("abcdef")
        self.assertEqual(str(r.delete(-2, -1)), "abcdf")
        self.assertEqual(str(r.delete(0, 100)), "")
        self.assertEqual(str(r.delete(3, 3)), "abcdef")
        self.assertEqual(str(r.delete(4, 2)), "abcdef")

    def test_delete_all(self):
        r = Rope("abc").delete(0, 3)
        self.assertEqual(str(r), "")
        self.assertEqual(len(r), 0)

    def test_split(self):
        r = Rope("abcdef")
        left, right = r.split(3)
        self.assertEqual(str(left), "abc")
        self.assertEqual(str(right), "def")
        self.assertEqual(len(left) + len(right), len(r))

    def test_split_negative(self):
        left, right = Rope("abcdef").split(-2)
        self.assertEqual(str(left), "abcd")
        self.assertEqual(str(right), "ef")

    def test_concat_rope_and_str(self):
        a = Rope("foo")
        b = Rope("bar")
        self.assertEqual(str(a.concat(b)), "foobar")
        self.assertEqual(str(a.concat("baz")), "foobaz")

    def test_concat_rejects_other(self):
        with self.assertRaises(TypeError):
            Rope("a").concat(5)  # type: ignore[arg-type]

    def test_find(self):
        r = Rope("the quick brown fox")
        self.assertEqual(r.find("quick"), 4)
        self.assertEqual(r.find("quick", 5), -1)
        self.assertEqual(r.find("missing"), -1)
        self.assertEqual(r.find(""), 0)
        self.assertEqual(r.find("", 4), 4)

    def test_find_rejects_non_string(self):
        with self.assertRaises(TypeError):
            Rope("abc").find(5)  # type: ignore[arg-type]


class RopeBalanceTests(unittest.TestCase):
    def test_repeated_inserts_keep_height_bounded(self):
        r = Rope("")
        for i in range(200):
            r = r.insert(len(r), "x")
        self.assertEqual(len(r), 200)
        # The constant is 32 in the implementation; allow a little slack for
        # the rebuild that happens on the first insert past the limit.
        self.assertLessEqual(r.height(), 33)
        self.assertEqual(str(r), "x" * 200)

    def test_repeated_deletes_keep_height_bounded(self):
        r = Rope("x" * 200)
        for _ in range(150):
            r = r.delete(0, 1)
        self.assertEqual(len(r), 50)
        self.assertLessEqual(r.height(), 33)
        self.assertEqual(str(r), "x" * 50)

    def test_interleaved_operations_preserve_content(self):
        r = Rope("abcdef")
        r = r.insert(2, "XY")
        r = r.delete(0, 1)
        r = r.insert(len(r), "!")
        r = r.delete(1, 3)
        self.assertEqual(str(r), "bcdef!")

    def test_empty_rope_operations(self):
        r = Rope("")
        self.assertEqual(str(r.insert(0, "a")), "a")
        self.assertEqual(str(r.delete(0, 1)), "")
        left, right = r.split(0)
        self.assertEqual(str(left), "")
        self.assertEqual(str(right), "")


if __name__ == "__main__":
    unittest.main()
