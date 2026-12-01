"""Regression set from the real catalogue collected on 30 Nov 2026 (Barbora vs Rimi names).
Pairs were judged by reading the names; confirm them against the product pages before using
these numbers in the term paper."""
import pytest
from matching import compare, features

SAME = [  # (Barbora name, Barbora brand, Rimi name)
    ("Kokosų gėrimas ALPRO BARISTA, 1 l", "ALPRO", "Kokosų gėrimas ALPRO Barista, 1L"),
    ("Augalinis migdolų gėrimas VALSOIA BARISTA, 1 l", "VALSOIA", "Migdolų gėrimas VALSOIA BARISTA, 1 l"),
    ("Avižų gėrimas be pridėtinio cukraus VALSOIA, 1 l", "VALSOIA", "Avižų gėrimas VALSOIA, nepapildyta cukrumis, 1 l"),
    ("Migdolų gėrimas be cukraus ZERO, 1 l", "VALSOIA", "Augalinis migdolų gėrimas VALSOIA ZERO, 1 l"),
    ("Kokosų gėrimas su ryžiais ALPRO, 1 l", "ALPRO", "Kokosų ir ryžių gėrimas be laktozės, be dirbtinių konservantų ALPRO,1 l"),
    ("Sojų gėrimas ALPRO PLANT PROTEIN, šokolado skonio, 1 l", "ALPRO", "Šokolado skonio sojos gėrimas su kalciu ir vitaminais ALPRO PLANT PROTEIN, 1 l"),
    ("Migdolų gėrimas VALSOJA su kalciu ir vitaminais, 1 l", "VALSOJA", "Migdolų gėrimas VALSOIA , 1 l"),
    # confirmed by the pack photos on 1 Dec 2026: Rimi adds label claims that Barbora leaves out
    ("Avižų gėrimas ALPRO, 1 l", "ALPRO", "Avižų gėrimas be laktozės, be pieno baltymo, be pridėto cukraus ALPRO, 1 l"),
]
DIFFERENT = [
    ("Sojų gėrimas ALPRO su mačia, 1 l", "ALPRO", "Sojos gėrimas natūralus +CA ALPRO, 1 l"),            # matcha flavour
    ("Kokosų gėrimas VALSOIA, 1 l", "VALSOIA", "Kokosų gėrimas be cukraus su kalciu ir vitaminais VALSOIA, 1 l"),  # sugar-free
    ("Avižų gėrimas ALPRO BARISTA, 1 l", "ALPRO", "Kokosų gėrimas ALPRO Barista, 1L"),                    # oat vs coconut
    ("Migdolų gėrimas BARISTA WELL DONE, 1 l", "WELL DONE", "Migdolų gėrimas VALSOIA BARISTA, 1 l"),       # brand
]


@pytest.mark.parametrize("b,brand,r", SAME)
def test_same_products_match(b, brand, r):
    assert compare(features(b, brand), features(r))[0] == "match", compare(features(b, brand), features(r))


@pytest.mark.parametrize("b,brand,r", DIFFERENT)
def test_different_products_do_not_match(b, brand, r):
    assert compare(features(b, brand), features(r))[0] != "match"


def test_photos_rescue_and_never_override_type():
    a = features("Avižų gėrimas ALPRO Protein, 1 l", "ALPRO"); b = features("Avižų gėrimas ALPRO, 1 l")
    assert compare(a, b)[0] == "uncertain"
    assert compare(a, b, photo_distance=3)[0] == "match"          # same pack shot settles it
    oat, coco = features("Avižų gėrimas ALPRO, 1 l", "ALPRO"), features("Kokosų gėrimas ALPRO, 1 l")
    assert compare(oat, coco, photo_distance=0)[0] == "no"        # a photo never merges different drinks
    bar = features("Avižų gėrimas ALPRO BARISTA, 1 l", "ALPRO")
    assert compare(oat, bar, photo_distance=2)[0] == "uncertain"  # variant differs: a person decides
    assert compare(oat, bar, photo_distance=20)[0] == "no"
