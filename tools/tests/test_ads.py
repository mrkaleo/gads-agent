from gads_lib.ads import validate_rsa


def test_rsa_valido():
    assert validate_rsa(["a", "b", "c"], ["d1", "d2"]) == []


def test_rsa_poucos_titulos():
    errors = validate_rsa(["a", "b"], ["d1", "d2"])
    assert len(errors) == 1
    assert "títulos" in errors[0]


def test_rsa_titulo_longo():
    errors = validate_rsa(["x" * 31, "b", "c"], ["d1", "d2"])
    assert any("30" in e for e in errors)


def test_rsa_descricao_longa_e_poucas():
    errors = validate_rsa(["a", "b", "c"], ["y" * 91])
    assert len(errors) == 2
