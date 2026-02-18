---
title: "CV Paul Fils Rasolo"
author: "Paul Fils Rasolo"
date: ""
geometry: "margin=1cm"
mainfont: Arial
fontsize: 10pt
---

# {{ name|upper }}

**{{ title }}**

- {{ location }}
- {{ email }}
- {{ phone }}
{% if linkedin %}- {{ linkedin }}{% endif %}
{% if github %}- {{ github }}{% endif %}

---

## COMPÉTENCES

{% for group in skill_groups %}
**{{ group.name }}**: {{ group.skills|join(', ') }}
{% endfor %}

---

## CERTIFICATIONS

{% for cert in certifications.obtained %}
- {{ cert }}
{% endfor %}

---

## LANGUES

{% for lang in languages %}
- **{{ lang.language }}**: {{ lang.level }}
{% endfor %}

---

## DISPONIBILITÉ

**IMMÉDIATE** - {{ availability.type }}

---

## PROFIL

{{ profile_text }}

---

## EXPÉRIENCE

{% for exp in experience %}
### {{ exp.title }}

{{ exp.company }} | {{ exp.duration }}{% if exp.location %} | {{ exp.location }}{% endif %}

{% for a in exp.achievements %}
- {{ a }}
{% endfor %}
{% endfor %}

---

## PROJETS

{% for project in projects %}
### {{ project.title }}

*{{ project.tech }}*

{{ project.description }}
{% endfor %}

---

## FORMATION

{% for edu in education %}
### {{ edu.degree }}

{{ edu.school }} | {{ edu.year }}
{% endfor %}
