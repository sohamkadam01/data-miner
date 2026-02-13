PROMPT_TEMPLATES = {
    'qa': """Use the following pieces of context to answer the question at the end.
If you don't know the answer, just say that you don't know, don't try to make up an answer.

Context:
{context}

Question: {question}

Answer (be concise and informative):""",

    'summary': """Summarize the following text in {max_length} words or less:

{text}

Summary:""",

    'entity_extraction': """Extract all named entities (people, organizations, locations, dates, technical terms) from the following text.
Return them as a comma-separated list:

{text}

Entities:""",

    'relationship': """Identify the main relationships between concepts in this text.
Format as: concept1 -> relationship -> concept2

{text}

Relationships:""",

    'hypothesis': """Based on the following information, generate 3 interesting hypotheses or questions for further research:

{context}

Hypotheses:"""
}