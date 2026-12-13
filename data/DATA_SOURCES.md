# 上海夏季气温与电力负荷

合约按北京时间 6 月 1 日至 8 月 31 日的 92 天结算。对每一天的日均温减去基温，取正部后求和，即为制冷度日（CDD）。时区固定为 UTC+8，格点按 24 小时等权平均，机场按 8 个指定时次等权平均。

| 来源与获取入口 | 数据期 | 变量及用途 | 处理限制 |
|---|---|---|---|
| [Copernicus ERA5](https://doi.org/10.24381/cds.adbb2d47) 经 [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) 归档 | 1960–2025 年 | 31.25°N、121.25°E 的 2 米气温，生成 CDD18 和定价面板 | 只选 ERA5，取最近格点并关闭高程订正。1960–1979 年为较长训练窗补足历史 |
| [ERA5 单层逐时数据](https://doi.org/10.24381/cds.adbb2d47) 的月度 GRIB1 档案 | 2016–2025 年 5–8 月 | 同一格点 2 米气温，用于比对归档精度 | 5 月最后 8 小时用于北京时间换日。两个版本同源，不能作为独立观测 |
| [NOAA ISD](https://www.ncei.noaa.gov/products/land-based-station/integrated-surface-database) | 1980–2025 年，另取 1979 年末记录 | 虹桥机场 583670-99999 的整点气温及质量码 | 日均温采用北京时间 02、05、08、11、14、17、20、23 时。仅从同站记录补报 |
| [NOAA GHCNh](https://www.ncei.noaa.gov/products/global-historical-climatology-network-hourly) | 2025 年 | CHI0000ZSSS 的气温和质量码，衔接 ISD | 与 ISD 有同源记录，重合时次按 ISD 优先 |
| [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/request/download.phtml) | 1990–2025 年 | ZSSS 的 METAR 摄氏气温，补充同站缺测 | 已标记与 ISD 疑值重合的时次，另算剔除后的敏感性 |
| 上海市政府、国家发改委、市经济信息化委及公开报道 | 2010–2025 年 | 城市迎峰度夏最高功率，单位万千瓦 | 汇编年份、采样频率和夏季范围有差异。仅用于事后相关性检验 |

## 公开数据与可复算范围

- [格点夏季日均温](era5_daily.csv)含 1960–2025 年每年 92 个夏季日值，单位 °C。复算 2016–2026 年报价时，每个训练窗只取该报价年前 25 个完整夏季。1960 年起的早期记录用于原研究的长窗口比较。
- [逐年基差](../results/annual_basis.csv)含 1980–2025 年的格点与机场指数。用 `era5_cdd` 减去 `station_cdd18` 得到 `basis`。在机场 CDD24 上取 2006–2015 年均值作为购电预算基准。公开复核从机场年度指数开始。
- 2026 年仅复算估值及固定报价下的压力情景。报告另列的 2026 年实况、原始 GRIB 比对及电力需求核验不在本仓库的复算范围内。

## 观测和处理口径

历史归档可按 [Open-Meteo 示例请求](https://archive-api.open-meteo.com/v1/archive?latitude=31.25&longitude=121.25&start_date=2025-05-31&end_date=2025-08-31&hourly=temperature_2m&models=era5&timezone=GMT&elevation=nan&cell_selection=nearest) 分年获取。小时戳加 8 小时后按当地日历日期聚合，日均温取完整 24 小时均值。上游历史修订可能造成差异。

机场每个时次依次采用 ISD、GHCNh 和 IEM。连续缺报 1–5 小时采用同站线性插值，6–18 小时先按同站日变化调整，超过 18 小时不补。每天须至少有 5 个实测整点，且 8 个标准时次均有可用值。年度直接观测比例见 `direct_rate`。

[逐年定价](../results/pricing.csv)中的 `Burn`、`Burn_trend`、`OU` 和 `OU_plus` 依次表示原始燃烧、趋势调整燃烧、基础 OU 和修正 OU。[结算表](../results/settlement.csv)以 `archive_` 开头的列为主口径，以 `local_` 开头的列仅供比较本地 GRIB 提取版本。金额单位为人民币元。

## 资料署名

含经处理的 Copernicus Climate Change Service information（2026）。欧盟委员会和 ECMWF 对资料的后续使用不承担责任。Open-Meteo 的数据归属依 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 标注。第三方资料的使用遵循各自来源条款，仓库的 MIT 许可适用于代码。
