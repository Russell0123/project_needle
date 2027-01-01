import unittest
from copy import deepcopy
from emb_conformance import compare, expected


def leaves(value,path=()):
    if isinstance(value,(dict,list)):
        for key in value if isinstance(value,dict) else range(len(value)):
            yield from leaves(value[key],path+(key,))
    else:
        yield path,value


class Conformance(unittest.TestCase):
    def test_all_fields(self):
        fixtures = expected()
        self.assertEqual(set(fixtures),{"rectangle","two_colors","hole","satin"})
        numbers = others = 0
        for case,doc in fixtures.items():
            self.assertFalse(compare(case,doc))
            self.assertEqual(doc["object_count"],len(doc["objects"]))
            for path,value in leaves(doc):
                bad = deepcopy(doc)
                node = bad
                for key in path[:-1]:
                    node = node[key]
                if type(value) in (int,float):
                    numbers += 1
                    node[path[-1]] = value + .001
                else:
                    others += 1
                    node[path[-1]] = not value if type(value)==bool else value+"!"
                self.assertTrue(compare(case,bad),(case,path))
            self.assertTrue(compare(case,{}))
        print("rejected numeric:",numbers,"other:",others)

    def test_structure(self):
        a = expected()["two_colors"]
        a["objects"].reverse()
        self.assertTrue(compare("two_colors",a))
        b = expected()["hole"]
        b["objects"][0]["holes"].clear()
        self.assertTrue(compare("hole",b))
        c = expected()["rectangle"]
        c["object_count"] = True
        self.assertTrue(compare("rectangle",c))


if __name__=="__main__":
    unittest.main()
