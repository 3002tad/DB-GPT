---
name: dashboard-filter-configuration
description: Configure Dashboard global filters with real fields, options, widget query parameters and consistent share-page filtering; verify empty, single and multiple selections.
---

# Configure global filters

Use the current annotation, saved_schema and authorized source_context. History explains intent but cannot replace current objectives or evidence. Retain existing filter IDs. Explain changes in the user's language.

- Create a new filter with an unused ID through {"op":"add","path":"/filters/-","value":FILTER_OBJECT}. /filters/by-id/FILTER_ID locates an existing filter or one created earlier in the batch; it cannot directly create a new ID. Create the definition before updating affected widget queries and publication mappings.
- Synchronize label, field, type, default and options with affected query.filter_parameters, SQL, default_parameters and existing publication.filter_fields. Renaming the dropdown alone is insufficient.
- Use real fields. Prefer distinct_values for options; truncated=true is not a complete enumeration. Retain trusted options and do not treat the first sampled category as the only value.
- Filters have no targets field. A widget's query.filter_parameters determines whether it uses a filter ID. Choose semantically applicable widgets and explicitly exclude unconfigured empty-query widgets if needed. Do not apply a dimension where metric scope cannot be preserved.
- Unless the user restricts scope, a global filter covers all configured same-source widgets whose base tables have that dimension, including KPI, trend, gauge and new charts. A minimal patch reduces unrelated property changes; it must not arbitrarily narrow global coverage. A planning reference listing some widgets is not a user-imposed scope restriction.
- query.filter_parameters maps filter IDs to SQL parameter-name strings; ranges use {start_parameter,end_parameter}. Default parameters are an object, not arrays or field-to-filter mappings.
- multi_select defaults to [] and its bound parameter also defaults to []. Use category IN (:category) or NOT IN; the backend treats an empty list as no filter and safely expands multiple values. Do not use :category='all', equality, IS NULL or array parameters in non-IN expressions. Single-select all sentinels differ from list semantics.
- Single selection may use (:segment='all' OR segment=:segment). Date/numeric ranges use two parameters with the intended boundary semantics; do not treat multiple selection as single selection.
- Preserve grouping, aggregation, denominators and units. A filtered pie chart displaying only selected slices is normal; do not force all categories to remain.
- A filter field absent from the existing query output does not preclude filtering. If the base table has it, update preaggregation grain and parameters. Different presentations of the same metric/query, such as KPI and gauge, retain the same coverage unless the user explicitly requests different scope.
- Frozen publication queries have no filter placeholders and return inputs at the complete filtering grain. For new dimensions, update output_fields, GROUP BY and filter_fields. group_by and measures.output_field must exactly generate output_columns. Reaggregate averages/rates from numerators and denominators instead of summing computed ratios.
- Distinguish frozen inputs from display outputs. A KPI with output value keeps publication.group_by=[] and output_columns=["value"] after adding a channel filter. channel belongs in publication.query.output_fields and filter_fields only. Example inputs channel,amount; filter_fields={"channel_filter":"channel"}; measures=[{"source_field":"amount","output_field":"value","aggregation":"sum"}]. Filter first, then produce one total value.
- Do not remove publication, other filters or widgets to bypass validation. Use stable /filters/by-id/FILTER_ID, /widgets/by-id/WIDGET_ID/query and /widgets/by-id/WIDGET_ID/publication paths.

Repair parameter/field errors against the same objective when validation feedback arrives. The server checks empty, single and multiple selections; only validated proposals are available for user application.
