# Витрина населённых пунктов

Единица наблюдения — запись GeoNames класса P с положительной численностью. Вероятность попадания в выборку одинакова для всех подходящих записей. Генератор NumPy с seed 42 назначает записи случайный приоритет, потоковый отбор оставляет 30 000 наименьших приоритетов. Дата — последнее обновление записи на момент выгрузки.

| Колонка | Тип в pandas | Источник и расчёт | Вход модели |
|---|---|---|---|
| id | int64 | GeoNames.geonameid, первичный ключ | Нет |
| name | str | GeoNames.name, исходное написание | Нет |
| lat | float64 | Широта в градусах | Да |
| lng | float64 | Долгота в градусах | Да |
| feature_class | str | Класс объекта GeoNames | Нет |
| feature_code | str | Тип объекта GeoNames | Да |
| iso2 | str | Код страны GeoNames | Да |
| population | Int64 | Число жителей, целевая переменная | Нет |
| dem | Int32 | Высота DEM, метры | Да |
| timezone | str | Часовой пояс GeoNames | Нет |
| modified | datetime64[us] | Дата последнего изменения GeoNames | Нет |
| iso3 | string | World Cities, соответствие ISO2 → ISO3 | Нет |
| catalog_cities | Int64 | World Cities, количество строк страны | Нет |
| country | string | World Population, название страны | Нет |
| continent | string | World Population, континент страны | Нет |
| area | Int64 | World Population, площадь в км² | Нет |
| country_population | Int64 | World Population, жители страны в 2022 году | Нет |
| name_length | int64 | Длина названия в символах | Да |
| words | int64 | Число слов по пробельным символам | Да |
| digits | int64 | Количество цифр в названии | Да |
| hyphen | int64 | В названии есть дефис | Да |
| ascii_name | int64 | Все символы входят в ASCII | Да |
| north | int64 | Широта ≥ 0 | Да |
| east | int64 | Долгота ≥ 0 | Да |
| abs_lat | float64 | Абсолютная широта | Да |
| sin_lat | float64 | sin от lat в радианах | Да |
| cos_lat | float64 | cos от lat в радианах | Да |
| sin_lng | float64 | sin от lng в радианах | Да |
| cos_lng | float64 | cos от lng в радианах | Да |
| administrative | int64 | Код начинается с PPLA или PPLC | Да |
| year | int32 | Год изменения | Нет |
| month | int32 | Месяц изменения | Нет |
| weekday | int32 | День недели, понедельник = 0 | Нет |
| weekend | bool | День недели ≥ 5 | Нет |
| days_since_1990 | int64 | Дни от 1 января 1990 года | Нет |
| country_count | int64 | Количество записей страны в витрине | Нет |
| country_freq | float64 | Доля записей страны в витрине | Нет |
| country_dem_median | Float64 | Медиана DEM страны в витрине | Нет |
| dem_delta | Float64 | DEM минус медиана страны в витрине | Нет |
| saint_name | bool | Слово san, saint или santa без учёта регистра | Нет |
| river_name | bool | Слово river, rio или río без учёта регистра | Нет |

API принимает шесть исходных полей. Производные входы строит та же функция derive, что и при обучении. ID, цель, дата редактирования и агрегаты полной выборки исключены из модели. Числовые пропуски заменяет медиана обучающей части. Численность от 10 000 соответствует классу 1.
