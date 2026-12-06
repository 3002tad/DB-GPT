# Store marketing

Cream surfaces, orange accents and hard shadows. Connect campaign redemptions, channel contribution and store performance. The demonstration uses synthetic data.

Use this visual reference with dashboard-builder. Titles and chart kinds are suggestions; choose actual metrics and queries from the selected source. The reference contains no executable SQL or sample metric values.

```json
{
  "selection": "catalog:store-marketing",
  "title": "Store marketing",
  "description": "Cream surfaces, orange accents and hard shadows. Connect campaign redemptions, channel contribution and store performance. The demonstration uses synthetic data.",
  "theme": {
    "preset": "warm",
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
        "widget_id": "campaigns",
        "x": 0,
        "y": 0,
        "w": 3,
        "h": 4,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": 40
      },
      {
        "widget_id": "redemptions",
        "x": 3,
        "y": 0,
        "w": 3,
        "h": 4,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": 40
      },
      {
        "widget_id": "basket",
        "x": 6,
        "y": 0,
        "w": 3,
        "h": 4,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": 40
      },
      {
        "widget_id": "reach",
        "x": 9,
        "y": 0,
        "w": 3,
        "h": 4,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": 40
      },
      {
        "widget_id": "trend",
        "x": 0,
        "y": 4,
        "w": 8,
        "h": 8,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": 40
      },
      {
        "widget_id": "channels",
        "x": 8,
        "y": 4,
        "w": 4,
        "h": 8,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": 40
      },
      {
        "widget_id": "promotions",
        "x": 0,
        "y": 12,
        "w": 6,
        "h": 7,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": 40
      },
      {
        "widget_id": "revenue",
        "x": 6,
        "y": 12,
        "w": 6,
        "h": 7,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": 40
      },
      {
        "widget_id": "ledger",
        "x": 0,
        "y": 19,
        "w": 12,
        "h": 7,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": 40
      },
      {
        "widget_id": "venues",
        "x": 0,
        "y": 26,
        "w": 5,
        "h": 7,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": 40
      },
      {
        "widget_id": "conversion",
        "x": 5,
        "y": 26,
        "w": 3,
        "h": 7,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": 40
      },
      {
        "widget_id": "visits",
        "x": 8,
        "y": 26,
        "w": 4,
        "h": 7,
        "min_w": null,
        "min_h": null,
        "max_w": null,
        "max_h": 40
      }
    ],
    "mobile_strategy": "stack"
  },
  "compatibility": {
    "catalog_template_id": "store-marketing",
    "catalog_presentation": {
      "style": "marketing",
      "reference": "https://sive.antv.antgroup.com/bY0qQaJRMm5PRxG3KANM"
    }
  },
  "widgets": [
    {
      "id": "campaigns",
      "suggested_type": "kpi",
      "reference_title": "Campaigns",
      "style": {},
      "colors": []
    },
    {
      "id": "redemptions",
      "suggested_type": "kpi",
      "reference_title": "Campaign redemptions",
      "style": {},
      "colors": []
    },
    {
      "id": "basket",
      "suggested_type": "kpi",
      "reference_title": "Average redemption basket",
      "style": {},
      "colors": []
    },
    {
      "id": "reach",
      "suggested_type": "kpi",
      "reference_title": "Campaign reach",
      "style": {},
      "colors": []
    },
    {
      "id": "trend",
      "suggested_type": "line",
      "reference_title": "Redemption trends",
      "style": {},
      "colors": []
    },
    {
      "id": "channels",
      "suggested_type": "pie",
      "reference_title": "Channel contribution",
      "style": {},
      "colors": []
    },
    {
      "id": "promotions",
      "suggested_type": "bar",
      "reference_title": "Top campaigns",
      "style": {},
      "colors": []
    },
    {
      "id": "revenue",
      "suggested_type": "bar",
      "reference_title": "Revenue trend by channel",
      "style": {},
      "colors": []
    },
    {
      "id": "ledger",
      "suggested_type": "table",
      "reference_title": "Campaign details",
      "style": {},
      "colors": []
    },
    {
      "id": "venues",
      "suggested_type": "bar",
      "reference_title": "Revenue by store",
      "style": {},
      "colors": []
    },
    {
      "id": "conversion",
      "suggested_type": "kpi",
      "reference_title": "Reach-to-redemption rate",
      "style": {},
      "colors": []
    },
    {
      "id": "visits",
      "suggested_type": "bar",
      "reference_title": "Store visits by channel",
      "style": {},
      "colors": []
    }
  ]
}
```
