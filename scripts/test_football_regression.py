import unittest
from scripts.check_football_regression import historical_diff

HEADER = "date,home_team,away_team,home_score,away_score,tournament,city,country,neutral\n"
A = "2020-01-01,A,B,1,0,Friendly,X,Y,TRUE\n"
B = "2020-01-02,B,C,2,0,Friendly,X,Y,TRUE\n"
C = "2020-01-03,C,A,0,0,Friendly,X,Y,TRUE\n"

def snapshot(*rows):
    return (HEADER + "".join(rows)).encode()

class FootballRegressionTests(unittest.TestCase):
    def test_append(self):
        self.assertEqual(historical_diff(snapshot(A,B), snapshot(A,B,C)), ({}, {}))

    def test_deletion(self):
        removed, added = historical_diff(snapshot(A,B), snapshot(B))
        self.assertEqual((sum(removed.values()), sum(added.values())), (1,0))

    def test_score_revision(self):
        removed, added = historical_diff(snapshot(A,B), snapshot(A.replace(",1,0,", ",2,0,"),B))
        self.assertEqual((sum(removed.values()), sum(added.values())), (1,1))

    def test_duplicate_loss(self):
        removed, added = historical_diff(snapshot(A,A,B), snapshot(A,B))
        self.assertEqual(sum(removed.values()), 1)

    def test_unchanged(self):
        self.assertEqual(historical_diff(snapshot(A,B), snapshot(B,A)), ({}, {}))

if __name__ == "__main__":
    unittest.main()
