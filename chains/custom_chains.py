try:
    from langchain_core.prompts import PromptTemplate
    from langchain_core.runnables import RunnableSequence
    from langchain_openai import ChatOpenAI
except ImportError:  # pragma: no cover - optional dependency
    PromptTemplate = None
    RunnableSequence = None
    ChatOpenAI = None


from output_parsers import summary_parser, ice_breaker_parser, topics_of_interest_parser

if ChatOpenAI is not None:
    llm = ChatOpenAI(temperature=0, model="gpt-4o-mini")
    llm_creative = ChatOpenAI(temperature=1, model="gpt-4o-mini")
else:
    llm = None
    llm_creative = None


def get_summary_chain() -> RunnableSequence:
    if (
        llm is None
        or PromptTemplate is None
        or RunnableSequence is None
        or summary_parser is None
    ):
        raise RuntimeError(
            "LangChain dependencies are missing. "
            "Install langchain-core and langchain-openai to use summary chains."
        )
    summary_template = """
         given the information about a person from linkedin {information} I want you to create:
         1. a short summary
         2. two interesting facts about them
         \n{format_instructions}
     """

    summary_prompt_template = PromptTemplate(
        input_variables=["information"],
        template=summary_template,
        partial_variables={
            "format_instructions": summary_parser.get_format_instructions()
        },
    )

    return summary_prompt_template | llm | summary_parser


def get_interests_chain() -> RunnableSequence:
    if (
        llm is None
        or PromptTemplate is None
        or RunnableSequence is None
        or topics_of_interest_parser is None
    ):
        raise RuntimeError(
            "LangChain dependencies are missing. "
            "Install langchain-core and langchain-openai to use interest chains."
        )
    interesting_facts_template = """
         given the information about a person from linkedin {information} I want you to create:
         3 topics that might interest them
        \n{format_instructions}
     """

    interesting_facts_prompt_template = PromptTemplate(
        input_variables=["information"],
        template=interesting_facts_template,
        partial_variables={
            "format_instructions": topics_of_interest_parser.get_format_instructions()
        },
    )

    return interesting_facts_prompt_template | llm | topics_of_interest_parser


def get_ice_breaker_chain() -> RunnableSequence:
    if (
        llm is None
        or PromptTemplate is None
        or RunnableSequence is None
        or ice_breaker_parser is None
    ):
        raise RuntimeError(
            "LangChain dependencies are missing. "
            "Install langchain-core and langchain-openai to use ice breaker chains."
        )
    ice_breaker_template = """
         given the information about a person from linkedin {information} I want you to create:
         2 creative Ice breakers with them that are derived from their activity on Linkedin
        \n{format_instructions}
     """

    ice_breaker_prompt_template = PromptTemplate(
        input_variables=["information"],
        template=ice_breaker_template,
        partial_variables={
            "format_instructions": ice_breaker_parser.get_format_instructions()
        },
    )

    return ice_breaker_prompt_template | llm | ice_breaker_parser
