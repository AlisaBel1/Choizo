from matching import compare, features, parse_size


def st(a, b):
    return compare(features(*a), features(*b))[0]


def test_parse_size():
    assert parse_size("1 l") == (1000.0, "ml")
    assert parse_size("1000 ml") == (1000.0, "ml")
    assert parse_size("0,75 l") == (750.0, "ml")
    assert parse_size("225 g") == (225.0, "g")


def test_same_product_matches():
    assert st(("Avižų gėrimas ALPRO, 1 l", "ALPRO", "1 l"), ("Avižų gėrimas ALPRO, 1 l", None, "1 l")) == "match"


def test_barista_vs_plain_not_merged():
    assert st(("Avižų gėrimas ALPRO BARISTA, 1 l", "ALPRO", "1 l"), ("Avižų gėrimas ALPRO, 1 l", None, "1 l")) == "no"


def test_unsweetened_vs_barista_not_merged():
    assert st(("Migdolinis gėrimas be cukrų ALPRO, 1 l", "ALPRO", "1 l"),
              ("Migdolų gėrimas ALPRO Barista, 1 l", None, "1 l")) == "no"


def test_oat_vs_soy_and_sizes_differ():
    assert st(("Avižų gėrimas ALPRO, 1 l", "ALPRO", "1 l"), ("Sojų gėrimas ALPRO, 1 l", None, "1 l")) == "no"
    assert st(("Avižų gėrimas ALPRO, 1 l", "ALPRO", "1 l"), ("Avižų gėrimas ALPRO, 0,75 l", None, "0,75 l")) == "no"


def test_brand_from_name_when_missing():
    assert features("Avižų gėrimas VALSOIA ZERO, 1 l")["brand"] == "VALSOIA"


def test_missing_brand_is_uncertain_not_match():
    assert st(("Avižų gėrimas, 1 l", None, "1 l"), ("Avižų gėrimas ALPRO, 1 l", "ALPRO", "1 l")) == "uncertain"


def test_paper_example_cross_language():
    """Term paper example: 'OatCo unsweetened oat drink 1 L' vs 'OatCo avižų gėrimas be cukraus 1000 ml'."""
    s, score, why = compare(features("OatCo unsweetened oat drink 1 L", "OatCo"),
                            features("OatCo avižų gėrimas be cukraus 1000 ml", "OatCo"))
    print(s, score, why)
    assert s == "match"


def test_unexplained_extra_word_is_not_merged_silently():
    # same type/size/brand/variant but one has an extra product-line word ("protein")
    s = st(("Avižų gėrimas ALPRO Protein, 1 l", "ALPRO", "1 l"), ("Avižų gėrimas ALPRO, 1 l", None, "1 l"))
    assert s == "uncertain"


def test_realistic_rimi_vs_barbora_names():
    # Barbora writes "Migdolinis ... be cukrų", Rimi "Migdolų ... be cukraus": same product
    assert st(("Migdolinis gėrimas be cukrų ALPRO, 1 l", "ALPRO", "1 l"),
              ("Migdolų gėrimas ALPRO be cukraus, 1 l", None, "1 l")) == "match"
    assert st(("Avižų gėrimas ALPRO BARISTA, 1 l", "ALPRO", "1 l"),
              ("Avižų gėrimas ALPRO Barista, 1 l", None, "1 l")) == "match"
