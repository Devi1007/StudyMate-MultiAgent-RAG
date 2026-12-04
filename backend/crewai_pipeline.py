import os
from crewai import Agent, Task, Crew, Process, LLM

def run_crewai_team(topic: str, evidence: str, question_count: int):
    """Execute three collaborating CrewAI agents using the configured local Ollama model."""
    model = os.getenv("OLLAMA_MODEL", "llama3.2")
    base_url = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
    llm = LLM(model=f"ollama/{model}", base_url=base_url, temperature=0.1)

    analyst = Agent(
        role="Content Analyst",
        goal="Extract accurate study points only from supplied evidence.",
        backstory="You are a careful academic analyst. Never add facts not present in the source.",
        llm=llm, allow_delegation=False, verbose=False
    )
    quiz_creator = Agent(
        role="Quiz Creator",
        goal="Create clear questions whose answers are directly supported by evidence.",
        backstory="You design fair quizzes and attach the exact source citation to every question.",
        llm=llm, allow_delegation=False, verbose=False
    )
    reviewer = Agent(
        role="Accuracy Reviewer",
        goal="Check every note and question against the evidence and remove unsupported content.",
        backstory="You are strict about factual grounding and citations.",
        llm=llm, allow_delegation=False, verbose=False
    )
    t1 = Task(
        description=f"Analyze the topic '{topic}'. Use ONLY this evidence:\n{evidence}\nReturn 3-5 concise study notes. Preserve source/location citations.",
        expected_output="A list of grounded notes with source and location citations.",
        agent=analyst
    )
    t2 = Task(
        description=f"Create exactly {question_count} multiple-choice questions for '{topic}' using ONLY the evidence below. Every question needs four options, answer, explanation, and citation.\n{evidence}",
        expected_output="JSON quiz array with question, options, answer, explanation, citation.source and citation.location.",
        agent=quiz_creator,
        context=[t1]
    )
    t3 = Task(
        description=(
            "Review the previous notes and quiz against the supplied evidence. "
            "Remove unsupported claims/questions. Return ONLY valid JSON with keys "
            "'notes' (array of {point,citation:{source,location}}), "
            "'quiz' (array of {question,options,answer,explanation,citation:{source,location}}), "
            "'review' (short string). Do not invent citations.\n"
            f"EVIDENCE:\n{evidence}"
        ),
        expected_output="Valid JSON containing reviewed notes, quiz and review.",
        agent=reviewer,
        context=[t1, t2]
    )
    crew = Crew(agents=[analyst, quiz_creator, reviewer],
                tasks=[t1, t2, t3], process=Process.sequential, verbose=False)
    return crew.kickoff().raw
