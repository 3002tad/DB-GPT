---
name: antv-g2-chart
title: G2 statistical charts
description: Choose charts from fields and analytical goals; configure axes, legends and interaction. Supports statistical charts, troubleshooting and G2 v5 visualization. Use dedicated tools for relationship networks and workflow editors instead of statistical-chart grammar.
version: 1.0.0
author: DB-GPT Dashboard Lab
skill_type: data_analysis
tags: [visualization, DB-GPT, Dashboard, G2 statistical charts]
---

# G2 statistical charts

Use for statistical charts, chart troubleshooting and G2 v5 visualization. Relationship networks and workflow editors require their own tools.

## Execution

Identify whether the goal is comparison, trend, distribution, correlation or composition before choosing a chart. Use bars for categorical comparison, lines for time trends, histograms/box plots for distribution and scatter plots for two continuous variables. Pie charts suit a few non-negative, additive categories.

Native Dashboards use supported visualization types and encoding; do not put G2 options into DashboardSchema. For standalone HTML, check the available G2 version first. G2 v5 uses Chart, options and render; combine layers in view.children, destroy charts on unmount and update the container on resize. Convert numeric/date fields before rendering so numeric strings are not treated as categories.

Do not rely on color alone. With many categories, state any Top N restriction and retain full data in a detail table. Preserve the complete time range and chronological order; do not truncate a bar chart's zero baseline to exaggerate change.

## Conversation example

When labels overlap, inspect their actual length and category count. Suggest a minimal useful fix such as rotation, horizontal bars or an explicit Top N, rather than repeatedly asking the user to choose a chart type.

## DB-GPT workflow

- Communicate in the user's language. Infer intent from selected data, history, Dashboards and annotations. State a reasonable consequential assumption and continue when possible; ask one specific question only for a gap that changes the result.
- Use selected databases for read-only discovery: fields, grain, units, date range, nulls and unique keys. Layout discussion can continue without data; actual metric generation needs a datasource. Clearly label illustrative values instead of presenting them as query results.
- For editable Dashboards, load dashboard-builder and use existing Dashboard tools: plan_dashboard followed by the existing confirmation/create flow. For changes, load_dashboard_draft first and propose version-matched modifications. Visual guidance supplements the business plan and does not bypass SQL validation, persistence or publication rules.
- Use report-generation tools when the user requests HTML. Do not silently replace a native Dashboard with an image or standalone HTML. Use only supported schema fields, chart types and theme properties, without arbitrary CSS or nonexistent layout enums. Adapt unsupported decoration to available colors/layout and explain differences.
- Preserve user data, metric scope and unchanged widgets. Metric changes require matching titles, units and definitions. Aggregate rates from total numerators/denominators. Do not invent targets, year-on-year data or forecasts.
- Before delivery, check empty results, long labels, narrow screens, light/dark themes, legends, zero/missing values and reduced-motion preferences. Claim only execution outcomes confirmed by tools.

## Resources and boundaries

This is a DB-GPT product skill. Do not change host-wide configuration, install external scripts or send data to reference websites. Use fonts supplied by the system/project and suitable language fallbacks when external fonts are unavailable. Preview styles are illustrative; actual business values come from selected data.

## Reference

Visual direction draws on [Sive's related skill](https://sive.antv.antgroup.com/skills/BMbJmx7wRmx19aDd4pKr). Rules were rewritten by DB-GPT Dashboard Lab; this is not an official Sive package.
