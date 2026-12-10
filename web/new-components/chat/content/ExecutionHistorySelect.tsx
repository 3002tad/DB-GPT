import { useTranslation } from 'react-i18next';

export default function ExecutionHistorySelect({
  steps,
  activeId,
  onSelect,
}: {
  steps: { id: string; title: string }[];
  activeId?: string;
  onSelect: (id: string) => void;
}) {
  const { t } = useTranslation();
  return (
    <div className='flex shrink-0 items-center gap-3 border-b border-gray-200 bg-white px-5 py-3 dark:border-gray-800 dark:bg-[#111217]'>
      <label htmlFor='execution-history-step' className='shrink-0 text-xs'>
        {t('execution_steps')}
      </label>
      <select
        id='execution-history-step'
        className='min-w-0 flex-1 rounded border border-gray-200 bg-transparent px-2 py-2 text-sm dark:border-gray-700'
        value={activeId || ''}
        onChange={event => onSelect(event.target.value)}
      >
        {!activeId && (
          <option value='' disabled>
            {t('execution_steps')}
          </option>
        )}
        {steps.map((step, index) => (
          <option key={step.id} value={step.id}>
            {index + 1}. {step.title}
          </option>
        ))}
      </select>
    </div>
  );
}
