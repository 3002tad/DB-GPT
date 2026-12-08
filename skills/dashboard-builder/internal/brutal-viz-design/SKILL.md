---
name: brutal-viz-design
title: Poster marketing
description: Highlight marketing results and contributions with bold headlines, clear blocks and hard edges. Suitable for brand campaigns, creative operations and marketing reviews; not the preferred style for dense health, financial-audit or monitoring screens.
version: 1.0.0
author: DB-GPT Dashboard Lab
skill_type: custom
tags: [design, DB-GPT, Dashboard, poster marketing]
---

# Poster marketing

Use this style for brand campaigns, creative operations and campaign reviews. Prefer a different layout for dense clinical, finance audit or on-call monitoring data.

Use dark outlines, short hard shadows, large headings and limited red, blue and yellow accents. Keep most data surfaces light and align them to the native Dashboard grid. Emphasize one conclusion per view. Use text to distinguish brand red from errors. Use the actual campaign dates and keep budget, spend, revenue and attribution separate. Define ROAS as attributed revenue divided by ad spend. Without attribution, avoid ROI claims. Label the metric and scope of Top N charts and calculate totals before truncating the ranking. Keep relevant campaign and channel details, units and calculation notes. Use background #F6F2E9, text #232324, red #E04A39, blue #4167D4 and yellow #E9CB55. Prefer borders and typography to continuous animation.

For a request to make the dashboard bolder, adjust hierarchy and emphasis. Preserve data and definitions, and use honest axis ranges.

## Dashboard workflow

- Respond in the user's language. Infer intent from the selected data, conversation, dashboard and annotations. State a reasonable assumption when it is enough to proceed. Ask a focused question when a missing detail would change the result.
- Use read-only discovery to verify fields, grain, units, date coverage, nulls and keys. Where data is unavailable, discuss the layout and ask for a source before generating metrics. Clearly label illustrative values.
- Follow dashboard-builder. Plan first and use the existing confirmation flow. When editing, load the existing draft and respect its revision. Use native Dashboard tools, schema fields and layouts. For requested HTML reports, use the report workflow. Explain any visual compromises.
- Preserve data, metric definitions and untouched components when editing. Update titles, units and definitions when metrics change. Aggregate numerators and denominators before calculating ratios. Avoid invented targets, comparisons or forecasts.
- Check empty results, long labels, small screens, color themes, legends, zeros and missing values. Report results verified by the tools. Use fonts already available to the project.


## Reference

[Visual inspiration from Sive](https://sive.antv.antgroup.com/skills/2k8mGw6PzbZLzBDj5ond). Dashboard Lab adapted the guidance for native DB-GPT dashboards.
