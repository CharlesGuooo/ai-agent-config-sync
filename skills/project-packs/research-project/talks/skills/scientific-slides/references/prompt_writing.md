# Prompt Writing for Slide Generation

How to phrase prompts for the two workflows: complete slides rendered as images (PDF
workflow) and standalone visuals for embedding (PPT workflow).

All numeric results and study descriptions below are illustrative. Replace
with verified source material. Never put citations in a prompt: add verified references
afterwards as editable text. Attached scientific figures may be redrawn; compose
original quantitative figures deterministically in the final deck.

## Prompt Writing for Slide Generation

### Full Slide Prompts (PDF Workflow)

For complete slides, include:
1. **Slide type**: Title slide, content slide, diagram slide, etc.
2. **Title**: The slide title text
3. **Content**: Key points, bullet items, or descriptions
4. **Visual elements**: What imagery, icons, or graphics to include
5. **Design style**: Color scheme, mood, aesthetic

**Example prompts:**

```
Title slide:
"Title slide for a machine learning research talk. Title: 'Sparse Attention for Long-Context Language Models'. Subtitle: 'Conference talk'. Clean technical theme with a subtle token-grid pattern in the background. Navy blue and white color scheme."

Content slide:
"Presentation slide titled 'Key Findings'. Three bullet points: 1) Lower error at equal compute, 2) Robust to longer contexts, 3) No extra inference cost. Include simple icons. Clean, professional design with green and white colors."

Diagram slide:
"Presentation slide showing the research methodology. Title: 'Experimental Setup'. Flowchart showing: Data Collection → Train/Validation/Test Split → Training (3 seeds) → Evaluation on Held-out Benchmarks → Ablations. Professional academic style."
```

### Visual-Only Prompts (PPT Workflow)

For images to embed in PowerPoint, focus on the visual element only:

```
"Flowchart showing machine learning pipeline: Data Collection → Preprocessing → Model Training → Validation → Deployment. Clean technical style, blue and gray colors."

"Conceptual illustration of cloud computing with servers, data flow, and connected devices. Modern flat design, suitable for business presentation."

"Diagram of a reinforcement-learning loop: agent, environment, action, observation, reward. Educational style with labels, colorblind-friendly colors."
```

---
