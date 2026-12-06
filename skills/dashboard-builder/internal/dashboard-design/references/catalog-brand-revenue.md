# Brand revenue dashboard

Brand navigation and a hero area combine revenue metrics, a global market map, coverage and category contribution. The reference uses Northwind order lines and does not infer unavailable conversion rates or year-over-year growth.

Use this visual reference with dashboard-builder. Titles and chart kinds are suggestions; choose actual metrics and queries from the selected source. The reference contains no executable SQL or sample metric values.

```json
{
  "selection": "catalog:brand-revenue",
  "title": "Brand revenue dashboard",
  "description": "Brand navigation and a hero area combine revenue metrics, a global market map, coverage and category contribution. The reference uses Northwind order lines and does not infer unavailable conversion rates or year-over-year growth.",
  "theme": {
    "preset": "ocean",
    "mode": "light",
    "overrides": {
      "primary_color": null,
      "font_scale": null,
      "density": "comfortable",
      "card_radius": 16,
      "card_shadow": "none",
      "chart_palette": null,
      "kpi_style": "quiet",
      "table_style": null
    }
  },
  "layouts": {
    "columns": 12,
    "desktop": [
      {
        "widget_id": "hero",
        "x": 0,
        "y": 0,
        "w": 5,
        "h": 6,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": null
      },
      {
        "widget_id": "customers",
        "x": 5,
        "y": 0,
        "w": 3,
        "h": 3,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": null
      },
      {
        "widget_id": "regions",
        "x": 8,
        "y": 0,
        "w": 2,
        "h": 3,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": null
      },
      {
        "widget_id": "units",
        "x": 10,
        "y": 0,
        "w": 2,
        "h": 3,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": null
      },
      {
        "widget_id": "months",
        "x": 5,
        "y": 3,
        "w": 3,
        "h": 3,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": null
      },
      {
        "widget_id": "average",
        "x": 8,
        "y": 3,
        "w": 2,
        "h": 3,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": null
      },
      {
        "widget_id": "categories",
        "x": 10,
        "y": 3,
        "w": 2,
        "h": 3,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": null
      },
      {
        "widget_id": "world",
        "x": 0,
        "y": 6,
        "w": 6,
        "h": 8,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": null
      },
      {
        "widget_id": "coverage",
        "x": 6,
        "y": 6,
        "w": 3,
        "h": 8,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": null
      },
      {
        "widget_id": "activity",
        "x": 9,
        "y": 6,
        "w": 3,
        "h": 8,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": null
      },
      {
        "widget_id": "contribution",
        "x": 0,
        "y": 14,
        "w": 5,
        "h": 8,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": null
      },
      {
        "widget_id": "trend",
        "x": 5,
        "y": 14,
        "w": 7,
        "h": 8,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": null
      }
    ],
    "mobile_strategy": "stack"
  },
  "compatibility": {
    "catalog_template_id": "brand-revenue",
    "catalog_presentation": {
      "style": "brand",
      "reference": "用户提供的 PitchSide Pro 品牌经营驾驶舱参考图"
    }
  },
  "widgets": [
    {
      "id": "hero",
      "suggested_type": "kpi",
      "reference_title": "Net product revenue",
      "style": {
        "hero_image": "/dashboard-templates/assets/brand-revenue-hero.png"
      },
      "colors": []
    },
    {
      "id": "customers",
      "suggested_type": "kpi",
      "reference_title": "Ordering customers",
      "style": {
        "metric_icon": "team"
      },
      "colors": []
    },
    {
      "id": "regions",
      "suggested_type": "kpi",
      "reference_title": "Markets covered",
      "style": {
        "metric_icon": "global"
      },
      "colors": []
    },
    {
      "id": "units",
      "suggested_type": "kpi",
      "reference_title": "Units sold",
      "style": {
        "metric_icon": "shopping"
      },
      "colors": []
    },
    {
      "id": "months",
      "suggested_type": "kpi",
      "reference_title": "Months with sales",
      "style": {
        "metric_icon": "calendar"
      },
      "colors": []
    },
    {
      "id": "average",
      "suggested_type": "kpi",
      "reference_title": "Average net order line value",
      "style": {
        "metric_icon": "revenue"
      },
      "colors": []
    },
    {
      "id": "categories",
      "suggested_type": "kpi",
      "reference_title": "Categories sold",
      "style": {
        "metric_icon": "appstore"
      },
      "colors": []
    },
    {
      "id": "world",
      "suggested_type": "bar",
      "reference_title": "Global markets by net product revenue",
      "style": {},
      "colors": []
    },
    {
      "id": "coverage",
      "suggested_type": "kpi",
      "reference_title": "Market coverage",
      "style": {},
      "colors": []
    },
    {
      "id": "activity",
      "suggested_type": "table",
      "reference_title": "Latest market revenue",
      "style": {},
      "colors": []
    },
    {
      "id": "contribution",
      "suggested_type": "bar",
      "reference_title": "Category contribution",
      "style": {},
      "colors": []
    },
    {
      "id": "trend",
      "suggested_type": "line",
      "reference_title": "Monthly revenue trend",
      "style": {},
      "colors": []
    }
  ]
}
```
