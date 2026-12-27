from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from typing import Literal

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate


load_dotenv()
app = FastAPI()

llm_gemini = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    temperature=0,
)
# Groq is available as an alternative provider.
llm_groq = ChatGroq(
    model="qwen/qwen3.8-27b",
    temperature=0,
)

Sentiment = Literal["positif", "negatif", "netral"]
AspectCategory = Literal[
    "pengiriman",
    "rasa",
    "kualitas_produk",
    "harga",
    "pelayanan",
    "kemasan",
    "porsi",
    "kebersihan",
    "waktu_tunggu",
    "lokasi",
    "lainnya",
]


# Review input
class Review(BaseModel):
    text: str = Field(min_length=2, max_length=1000)


# Aspect analysis
class Aspect(BaseModel):
    category: AspectCategory = Field(
        description="The aspect being discussed in the customer review."
    )
    sentiment: Sentiment = Field(
        description="The sentiment of this specific aspect: positif, negatif, or netral."
    )


# Structured analysis output
class Analysis(BaseModel):
    label: Sentiment = Field(
        description="Overall review sentiment: positif, negatif, or netral."
    )
    score: int = Field(
        ge=1,
        le=10,
        description="Estimated sentiment score from 1 (very negative) to 10 (very positive).",
    )
    theme: str = Field(
        description="The main topic of the review, expressed as one lowercase English word."
    )
    aspects: list[Aspect] = Field(
        description="All relevant aspects mentioned in the review and their individual sentiments."
    )
    suggestion: str = Field(
        description="A practical recommendation in English based on the customer feedback."
    )


# Analysis prompt
SYSTEM_PROMPT = (
    "Analyze the customer review given by the user.\n\n"
    "Language rules:\n"
    "- The review may be written in Indonesian or English.\n"
    "- Understand informal language, slang, abbreviations, and mixed-language expressions.\n"
    "- Write theme and suggestion in English. Use the specified values for label and aspects.\n\n"
    "Return the following information:\n\n"
    "1. label: Overall sentiment. Must be positif, negatif, or netral.\n\n"
    "2. score: Sentiment score from 1 to 10.\n"
    "   1 = Extremely negative\n"
    "   2 = Very negative\n"
    "   3 = Negative\n"
    "   4 = Moderately negative\n"
    "   5 = Slightly negative or mixed\n"
    "   6 = Neutral or slightly positive\n"
    "   7 = Moderately positive\n"
    "   8 = Positive\n"
    "   9 = Very positive\n"
    "   10 = Extremely positive\n\n"
    "3. theme: The main topic of the review in one lowercase English word.\n\n"
    "4. aspects: Identify every relevant aspect mentioned in the review "
    "and classify its individual sentiment.\n\n"
    "5. suggestion: Based on the customer's review, make a relevant and effective suggestion of "
    "what the owner can do to improve. Write the suggestion in English.\n\n"
    "Available aspect categories:\n"
    "- pengiriman\n"
    "- rasa\n"
    "- kualitas_produk\n"
    "- harga\n"
    "- pelayanan\n"
    "- kemasan\n"
    "- porsi\n"
    "- kebersihan\n"
    "- waktu_tunggu\n"
    "- lokasi\n"
    "- lainnya\n\n"
    "Important rules:\n"
    "- A review can contain both positive and negative aspects.\n"
    "- Classify each aspect independently of the overall sentiment.\n"
    "- If an aspect has both positive and negative opinions, don't immediately classify it as netral, "
    "estimate whether the review leans positive or negative.\n"
    "- Each aspect must have its own sentiment.\n"
    "- Do not include aspects that are not mentioned.\n"
    "- Do not confuse the overall sentiment with individual aspect sentiments.\n"
    "- Use only the specified aspect categories."
)

prompt = ChatPromptTemplate.from_messages(
    [
        ("system", "{system_prompt}"),
        ("human", "Customer review: {review_text}"),
    ]
)

# Analysis workflow
chain = prompt | llm_gemini.with_structured_output(Analysis)


@app.post("/analyze")
def analyze(review: Review):
    try:
        response = chain.invoke(
            {"system_prompt": SYSTEM_PROMPT, "review_text": review.text}
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"LLM call failed: {e}")

    if response is None:
        raise HTTPException(
            status_code=502, detail="AI failed to generate a valid analysis."
        )

    return response
