# Clarity86 - Legal Design and Digital Rights in AI Hackathon 2026

This repository contains the material for the Legal Design and Digital Rights in AI hackathon organized by Professor Monica Palmirani (University of Bologna).

We present Clarity86, an AI system that helps EU citizens determine whether they have the **right to an explanation** under **Article 86 of the EU AI Act** for an AI-supported decision that affected them.

The repository contains the code for the system, the presentation slides, and two demo videos of the developed system.

---

## Slides

The slides used during the hackathon final presentation can be found at this [link](https://canva.link/f49hphurcsynevv).

## Demo

We provide two demo links as follows:
* One example of user which **has right to an explanation**: [demo link](https://drive.google.com/file/d/1j7fz71yy5wNjAXwJNlDJs_EycWOCTwAP/view?usp=sharing)
* One example of user which **has not right to an explanation**: [demo link](https://drive.google.com/file/d/1kh631LlkPyjByJNl2QX-l2qnFPwOAMU9/view?usp=sharing)


## System Architecture

The AI system is built on a neurosymbolic approach that combines multiple LLMs with a structured legal knowledge base (i.e., a knowledge graph) and a symbolic reasoner. Specifically, the LLMs are used to interpret the user's natural language input and, when necessary, generate clarification questions. The user-provided information is then integrated with our knowledge base, which includes the Akoma Ntoso version of the AI Act, the Charter of Fundamental Rights of the European Union, and a mock dataset for Article 49/71.

This aggregated information is subsequently passed to five LLMs, each responsible for assessing a different condition. The outputs are then processed by the symbolic reasoner to determine whether the user is entitled to the right to an explanation. If the assessment is successful, a final LLM generates a request that enables the user to exercise their rights under Article 86. The generated request incorporates information derived from the previously evaluated conditions.

![image](images/system_architecture.png)
---

## Run it

```powershell
# 1. create a virtual environment (optional)
python -m venv .venv
source .venv/bin/activate

# 2. install dependencies
pip install -r requirements.txt

# 3. add your key to .env for OpenAI (OPENAI_API_KEY)

# 4. start the server
python -m uvicorn backend.main:app --reload

# 5. open http://127.0.0.1:8000
```

## License

The project is released under the open data license cc-by 4.0 international

## Group Members
* Elena Della Valentina - eledellavalentina@gmail.com
* Marta Zoppello - zoppello.marta@gmail.com
* Edoardo Cecchinato - edoardocecchinato.ec@gmail.com
