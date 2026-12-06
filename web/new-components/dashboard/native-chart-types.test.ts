import { customizeAdvisor } from '@/components/chart/autoChart/advisor/pipeline';
import { customCharts } from '@/components/chart/autoChart/charts';
import { getChartType } from '@/components/chart/autoChart/helpers';
import { describe, expect, it } from 'vitest';

describe('native chart vocabulary', () => {
  it.each(['response_bar_chart', 'response_bar'] as const)('maps %s to a real categorical column spec', type => {
    const advisor = customizeAdvisor({ charts: customCharts });
    const data = [
      { dataset_id: 'historical', session_count: 100000 },
      { dataset_id: 'gap', session_count: 1750 },
    ];
    const analyzed = advisor.dataAnalyzer.execute({ data });
    if (!('data' in analyzed)) throw new Error('analysis failed');
    const generated = advisor.specGenerator.execute({
      data: analyzed.data,
      dataProps: analyzed.dataProps,
      chartTypeRecommendations: getChartType(type).map(chartType => ({ chartType, score: 1 })),
    });
    expect(
      'advices' in generated &&
        generated.advices?.some(advice => {
          const spec = advice.spec as { children?: { type?: string }[] } | undefined;
          return spec?.children?.some(child => child.type === 'interval');
        }),
    ).toBe(true);
  });
  it('maps advertised donut, bubble and heatmap types instead of losing their preference', () => {
    expect(getChartType('response_donut_chart')).toEqual(['donut_chart']);
    expect(getChartType('response_bubble_chart')).toEqual(['bubble_chart']);
    expect(getChartType('response_heatmap')).toEqual(getChartType('response_heatmap_chart'));
    expect(getChartType('response_table')).toEqual([]);
  });
});
