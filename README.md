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
   git clone <your-repo-url>
   cd CnN