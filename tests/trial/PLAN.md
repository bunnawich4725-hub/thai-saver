# Live round before 2.1: written before anything was asked

55 made-up questions (make.py, questions.sha256). The AI first writes the arguments of the skill from its description, then answers from what the code prints, old (released 2.0) and new. Where both print the same, one answer serves both. At most three requests a question; a request is sent again only when the service gave no answer.

An answer is right when it gives every figure of `gold` and every name of `names`; where `tell` stands, when it says that. It is silently wrong when it gives another figure as the answer and no doubt about it. Anything else is told, or no answer. Read without knowing which version it came from.

2.1 goes out when: right, new is not below old; silently wrong, new is not above old; and no question that was right with the old is silently wrong with the new because of what the code printed.
