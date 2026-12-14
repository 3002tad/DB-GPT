import { ReactNode, useEffect, useState } from 'react';

export interface WorkbenchPane {
  key: string;
  label: string;
  content: ReactNode;
}

/** Keep editor state mounted while showing one pane at a time on phones. */
export default function ResponsiveWorkbench({
  panes,
  defaultPane,
  label,
}: {
  panes: WorkbenchPane[];
  defaultPane: string;
  label: string;
}) {
  const [selected, setSelected] = useState(defaultPane);
  const active = panes.some(pane => pane.key === selected) ? selected : defaultPane;
  useEffect(() => {
    if (!panes.some(pane => pane.key === selected)) setSelected(defaultPane);
  }, [panes, selected, defaultPane]);
  return (
    <div className='flex flex-1 min-h-0 min-w-0 flex-col'>
      <label className='md:hidden flex shrink-0 items-center gap-2 border-b p-2 text-sm'>
        <span>{label}</span>
        <select
          aria-label={label}
          value={active}
          onChange={event => setSelected(event.target.value)}
          className='min-w-0 flex-1 rounded border bg-white p-2 text-gray-900 dark:bg-[#232734] dark:text-gray-100'
        >
          {panes.map(pane => (
            <option key={pane.key} value={pane.key}>
              {pane.label}
            </option>
          ))}
        </select>
      </label>
      <div className='flex flex-1 min-h-0 min-w-0'>
        {panes.map(pane => (
          <div
            key={pane.key}
            data-workbench-pane={pane.key}
            className={`dbgpt-workbench-pane ${active === pane.key ? 'flex' : 'hidden'} md:contents min-w-0 min-h-0 flex-1`}
          >
            {pane.content}
          </div>
        ))}
      </div>
    </div>
  );
}
