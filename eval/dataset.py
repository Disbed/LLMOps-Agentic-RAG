TEST_CASES = [
    {
        "question": "O que é Injeção de Dependência no FastAPI?",
        "reference": (
            "É uma forma de declarar, nas funções de operação de rota, as coisas "
            "de que elas precisam para funcionar (as dependências). O FastAPI se "
            "encarrega de fornecer essas dependências automaticamente, evitando "
            "repetição de código para lógica compartilhada, conexões com banco de "
            "dados e regras de segurança/autenticação."
        ),
    },
    {
        "question": "Posso declarar uma dependência assíncrona usada dentro de uma rota síncrona?",
        "reference": (
            "Sim. O FastAPI permite misturar livremente: uma dependência com "
            "async def pode ser usada dentro de uma rota def, e vice-versa. Não "
            "faz diferença, o FastAPI sabe lidar com os dois casos."
        ),
    },
    {
        "question": "O que é o OAuth2 e para que ele é usado?",
        "reference": (
            "OAuth2 é uma especificação que define diversas formas de lidar com "
            "autenticação e autorização, incluindo autenticação via aplicações de "
            "terceiros (o mecanismo por trás de 'Login with Google/Facebook/GitHub'). "
            "Ele não define como criptografar a comunicação — espera que a aplicação "
            "rode sobre HTTPS."
        ),
    },
    {
        "question": "Qual a diferença entre OAuth2 e OAuth1?",
        "reference": (
            "OAuth1 é mais complexo e incluía diretamente as especificações de "
            "como criptografar a comunicação. Não é muito usado hoje em dia. "
            "OAuth2 é mais simples nesse aspecto e não especifica criptografia, "
            "pois espera que a aplicação esteja em um servidor HTTPS."
        ),
    },
    {
        "question": "O FastAPI é compatível com o padrão OpenAPI?",
        "reference": (
            "Sim, o FastAPI gera automaticamente um esquema compatível com o "
            "OpenAPI a partir das rotas e modelos declarados, o que alimenta a "
            "documentação interativa (Swagger/ReDoc)."
        ),
    },
    {
        "question": "O que é o Typer mencionado na documentação do FastAPI?",
        "reference": (
            "Typer é descrito como 'o FastAPI das interfaces de linha de comando' "
            "— uma ferramenta para construir CLIs, feita pelo mesmo autor, seguindo "
            "ideias e uma experiência de desenvolvimento parecidas com as do FastAPI."
        ),
    },
    {
        "question": "Qual a capital da França?",
        "reference": None,
    },
    {
        "question": "Como configuro autenticação com JWT no Django?",
        "reference": None,
    },
]
