from app.policy import is_capabilities_question, normalize_campus, remove_forbidden_contacts, CAMPUS_QUESTION, infer_campus_from_message
from app.knowledge import make_chunks, validate_file


def test_require_campus():
    assert CAMPUS_QUESTION.startswith('Antes de responder')
    assert normalize_campus('  JUAZEIRO do Norte ') == 'juazeiro do norte'
    assert normalize_campus(None) == ''


def test_capabilities_exception():
    assert is_capabilities_question('O que você pode fazer?')
    assert not is_capabilities_question('Quantos livros posso pegar?')


def test_no_banned_address():
    assert 'biblioteca.juazeiro@ifce.edu.br' not in remove_forbidden_contacts('Use biblioteca.juazeiro@ifce.edu.br')


def test_chunks_preserve_pages():
    chunks = make_chunks([(3, 'Teste bibliográfico. ' * 80), (4, 'Estudo acadêmico. ' * 70)])
    assert chunks
    assert set(page for page, _ in chunks) == {3, 4}


def test_reject_fake_pdf():
    try:
        validate_file('manual.pdf', b'not pdf')
    except ValueError:
        return
    assert False, 'Deveria rejeitar arquivo inválido'


def test_infer_explicit_campus_and_not_city_mention():
    assert infer_campus_from_message('Sou do campus Fortaleza. Posso emprestar livros?') == 'fortaleza'
    assert infer_campus_from_message('Biblioteca de Juazeiro do Norte') == 'juazeiro do norte'
    assert infer_campus_from_message('Quero escrever um trabalho sobre a cidade de Fortaleza') == ''
