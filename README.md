# Pars-Nutrition: Multi-Agent Sports Nutrition System

This project implements a **Bounded and Coordinated Multi-Agent System** using **LangGraph**, **LangChain**, and **Pydantic (V2)** to provide safe, personalized sports nutrition and supplement plans.

## 🏗️ System Architecture

The system avoids the common LLM pitfalls of "stochastic hallucination" and unsafe dosage recommendations through a deterministic pipeline:

1. **Bio-Researcher Agent**: Performs Natural Language Processing (NLP) on user requests, queries a local secure **SQLite Database**, and extracts verified scientific boundaries.
2. **MacroCalculator Tool**: A deterministic Python layer that calculates the user's exact TDEE and calorie budget using the **Mifflin-St Jeor** formula, stripping the LLM of mathematical autonomy.
3. **Planner Agent**: Synthesizes the researcher's database findings and the exact calorie budget under strict **Pydantic Guardrails** to output a validated JSON meal plan.

## 🛡️ Guardrails & Safety Mechanisms
- **Context-Aware Guardrail**: Dynamically validates supplement dosages (e.g., permits up to 20g of Creatine during a verified *Loading Phase*, but strictly caps it at 5g during regular use).
- **Schema Enforcement**: Uses Pydantic to block any unsafe output before it reaches the end user.

## 🚀 How to Run

1. Clone the repository:
   ```bash
   git clone https://github.com/Kagean/Coach-Nutritionist_AI_Project
   cd Coach-Nutritionist_AI_Project
   
2. Install dependencies:

   ```bash
   pip install python-dotenv langgraph langchain-google-genai langchain-core

3. Initialize the local database:

   ```bash
   python database_manager.py

4. Run the multi-agent system:
   ```bash
   4. Configure your API key:
   Create a `.env` file in the root directory, get your API key from [Google AI Studio](https://aistudio.google.com/), and add it:
   GOOGLE_API_KEY="YOUR_API_KEY"
   
5. Run the multi-agent system: 
   ```bash
   python main.py 
   (At the bottom of the main file, in the RUN AND PRINT section, you can enter your body measurements and ask your question.)