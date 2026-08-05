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
        "question": "Qual a diferença entre OAuth2 e OAuth1?",
        "reference": (
            "OAuth1 é mais complexo e incluía diretamente as especificações de "
            "como criptografar a comunicação. Não é muito usado hoje em dia. "
            "OAuth2 é mais simples nesse aspecto e não especifica criptografia, "
            "pois espera que a aplicação esteja em um servidor HTTPS."
        ),
    },
    {
        "question": "Como funciona o processo hierárquico no CrewAI?",
        "reference": (
            "No processo hierárquico, um agente 'gerente' coordena o fluxo de "
            "trabalho: distribui as tarefas entre os agentes da crew com base em "
            "seus papéis e capacidades, e valida se os resultados atendem aos "
            "padrões exigidos. É preciso definir explicitamente process=Process.hierarchical, "
            "já que o padrão do CrewAI é o processo sequencial."
        ),
    },
    {
        "question": "Como criar uma tool customizada no CrewAI?",
        "reference": (
            "Há duas formas: subclassificar BaseTool, definindo name, description, "
            "args_schema (um modelo Pydantic para validar a entrada) e o método "
            "_run com a lógica da ferramenta; ou usar o decorador @tool para "
            "definir a ferramenta diretamente a partir de uma função."
        ),
    },
]
