---
name: technical-communication
description: How to communicate data engineering work - ticket comments (progress, resolved, blocked, handover, request for information), PR descriptions, QA and PROD deployment notices, investigation reports, status updates for managers and replies to other teams - in English, Portuguese from Portugal or Portuguese from Brazil, objective and technically precise. Use when turning technical notes, investigations or changes into text for tickets, PRs, emails or chat.
---

# Technical Communication

## When to use

- Writing a ticket comment, PR description, release notice or report.
- Replying to a request from another team.
- Explaining a blocker or an investigation result to a manager.

## Principles

1. **Lead with the outcome**: the first sentence says what happened or what is needed.
2. **Facts with evidence**: environment, dates, run ids, numbers, links. No vague "it seems to work".
3. **Say what is next and who owns it.**
4. **Fit the audience**: engineers get details; managers get impact, status and dates; other teams get what they need to do.
5. **No blame**: describe systems and causes, not people.
6. **Never invent facts**: missing information is a placeholder like `[run id]`, not a guess.
7. **No secrets or personal data**, even in internal tickets.

## Language

Write in the language the user asks for. When writing Portuguese, keep one variant consistently:

| English | Portugal | Brazil |
|---|---|---|
| file | ficheiro | arquivo |
| user | utilizador | usuário |
| team | equipa | equipe |
| screen | ecrã | tela |
| "I am validating" | estou a validar | estou validando |
| "on 2 March" | a 2 de março | em 2 de março |

Technical terms that teams use in English (pipeline, job, DAG, deploy, merge, rollback) can stay in English.

## Templates

### Ticket: progress update
```
Status: in progress
Done: <what was done, with evidence>
Findings: <what we know so far>
Next: <next step> - expected by <date>
```

### Ticket: resolved
```
Context: <what was reported, environment>
Root cause: <one or two sentences, with evidence>
Fix: <what changed> (PR <link>)
Validation: QA <result, date>; PROD <result, date>
Follow-up: <if any>
```

### Ticket: blocked
```
Blocked by: <dependency, team, access>
Impact: <what cannot proceed and since when>
Needed: <exactly what is needed, from whom>
Meanwhile: <what can still be done>
```

### Handover or request to another team
```
Hi <team>,
We need <specific action> on <object / environment> to <reason>.
Details: <ids, names, links>
Deadline / impact if not done: <...>
Thanks!
```

### Deployment notice
```
<Change> is available in <QA | PROD> since <date time>.
What changed: <1-3 bullets>
Validation: <evidence>
Action needed from you: <none | ...>
```

### Status update for a manager
```
<Topic>: <on track | at risk | blocked>
Progress: <what is done>
Risks / blockers: <and what is being done about them>
Next milestone: <what, when>
```

### Investigation report
```
Summary · Impact · Timeline · Evidence · Root cause · Fix · Validation · Prevention actions (owner, date)
```

## Example (Portuguese from Portugal)

```
Contexto: a DAG de carga de vendas falhou em QA a 02/03 (run 1234).
Causa: o job estava a ler o catálogo de PROD porque a variável de ambiente não era passada pelo wrapper.
Correção: o wrapper passa a receber o catálogo por parâmetro (PR #56).
Validação: execução em QA concluída com sucesso a 03/03; contagens iguais às esperadas.
Próximos passos: promover para PROD na release de 05/03.
```

## Checklist

- [ ] First sentence states the outcome or the request.
- [ ] Environment, dates and evidence included.
- [ ] Next step and owner stated.
- [ ] Language and variant consistent.
- [ ] No invented facts, secrets or personal data.
