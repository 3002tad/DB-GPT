import { App, ConfigProvider, type ConfigProviderProps } from 'antd';

/** Static overlays are mounted outside the normal React provider tree. */
export function configureStaticOverlays(locale: ConfigProviderProps['locale'], theme: ConfigProviderProps['theme']) {
  ConfigProvider.config({
    holderRender: children => (
      <ConfigProvider locale={locale} theme={theme}><App>{children}</App></ConfigProvider>
    ),
  });
  return () => ConfigProvider.config({ holderRender: undefined });
}
