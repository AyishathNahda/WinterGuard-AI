# Global location verification - December 19, 2026

Live requests to the local search API with public names. A pass requires a non-alternative record with the expected country and name after case, diacritic and punctuation folding. London also requires namesakes in GB and CA. The result column shows the matching record or the first returned record on failure. A suggested city does not count as a district match. These checks measure retrieval only, not boundary accuracy or environmental coverage.

| Search | Target | Result | Returned | Timezone | Count | HTTP | Notes |
|---|---|---|---|---|---:|---:|---|
| Al Azizia Doha | Al Azizia, QA | Fail | Doha QA | Asia/Qatar | 1 | 200 | City alternative only |
| Al Azizia | Al Azizia, QA | Fail | -  | - | 0 | 200 | No result |
| Al Aziziya | Al Aziziya, QA | Fail | Al-Aziziya IQ | Asia/Baghdad | 1 | 200 | Different place |
| Al Aziziyah | Al Aziziyah, QA | Fail | -  | - | 0 | 200 | No result |
| Doha, Qatar | Doha, QA | Pass | Doha QA | Asia/Qatar | 1 | 200 |  |
| Al Rayyan | Al Rayyan, QA | Pass | Al Rayyan QA | Asia/Qatar | 1 | 200 |  |
| الدوحة | Doha, QA | Pass | Doha QA | Asia/Qatar | 1 | 200 |  |
| Al Waab, Doha | Al Wa‘b, QA | Pass | Al Wa‘b QA | Asia/Qatar | 1 | 200 |  |
| Bangalore | Bengaluru, IN | Pass | Bengaluru IN | Asia/Kolkata | 2 | 200 |  |
| Bengaluru, India | Bengaluru, IN | Pass | Bengaluru IN | Asia/Kolkata | 1 | 200 |  |
| 東京 | Tokyo, JP | Pass | Tokyo JP | Asia/Tokyo | 1 | 200 |  |
| Kathmandu Nepal | Kathmandu, NP | Pass | Kathmandu NP | Asia/Kathmandu | 1 | 200 |  |
| Shibuya, Tokyo | Shibuya City, JP | Pass | Shibuya City JP | Asia/Tokyo | 1 | 200 |  |
| Thimphu, BT | Thimphu, BT | Pass | Thimphu BT | Asia/Thimphu | 1 | 200 |  |
| London | London, GB | Pass | London GB | Europe/London | 10 | 200 | UK and Canada both returned |
| London, Canada | London, CA | Pass | London CA | America/Toronto | 5 | 200 |  |
| Paris France | Paris, FR | Pass | Paris FR | Europe/Paris | 10 | 200 |  |
| München | Munchen, DE | Pass | München DE | Europe/Berlin | 10 | 200 |  |
| Munchen | Munchen, DE | Pass | München DE | Europe/Berlin | 10 | 200 |  |
| São Paulo, Brazil | Sao Paulo, BR | Pass | São Paulo BR | America/Sao_Paulo | 10 | 200 |  |
| Sao Paulo Brazil | Sao Paulo, BR | Pass | São Paulo BR | America/Sao_Paulo | 10 | 200 |  |
| Bogotá, Colombia | Bogota, CO | Pass | Bogotá CO | America/Bogota | 7 | 200 |  |
| Copacabana, Rio de Janeiro | Copacabana, BR | Pass | Copacabana BR | America/Sao_Paulo | 1 | 200 |  |
| Cusco, Peru | Cusco, PE | Pass | Cusco PE | America/Lima | 4 | 200 |  |
| Cape Town, South Africa | Cape Town, ZA | Pass | Cape Town ZA | Africa/Johannesburg | 1 | 200 |  |
| Nairobi | Nairobi, KE | Pass | Nairobi KE | Africa/Nairobi | 7 | 200 |  |
| Zanzibar | Zanzibar, TZ | Pass | Zanzibar TZ | Africa/Dar_es_Salaam | 2 | 200 |  |
| الجيزة | Giza, EG | Pass | Giza EG | Africa/Cairo | 1 | 200 |  |
| Westlands, Nairobi | Westlands, KE | Pass | Westlands KE | Africa/Nairobi | 1 | 200 |  |
| Toronto, ON, Canada | Toronto, CA | Pass | Toronto CA | America/Toronto | 1 | 200 |  |
| Brooklyn, New York | Brooklyn, US | Pass | Brooklyn US | America/New_York | 4 | 200 |  |
| San José, Costa Rica | San Jose, CR | Pass | San José CR | America/Costa_Rica | 10 | 200 |  |
| San Jose, USA | San Jose, US | Pass | San Jose US | America/Los_Angeles | 10 | 200 |  |
| Springfield | Springfield, US | Pass | Springfield US | America/Chicago | 10 | 200 |  |
| Sydney, Australia | Sydney, AU | Pass | Sydney AU | Australia/Sydney | 3 | 200 |  |
| Wānaka, New Zealand | Wanaka, NZ | Pass | Wanaka NZ | Pacific/Auckland | 1 | 200 |  |
| Bondi, Sydney | Bondi, AU | Pass | Bondi AU | Australia/Sydney | 1 | 200 |  |
| Apia, Samoa | Apia, WS | Pass | Apia WS | Pacific/Apia | 1 | 200 |  |
| London, United Kingdom | London, GB | Pass | London GB | Europe/London | 9 | 200 |  |
| Queenstown, NZ | Queenstown, NZ | Pass | Queenstown NZ | Pacific/Auckland | 1 | 200 |  |
| Paris, Texas, USA | Paris, US | Pass | Paris US | America/Chicago | 1 | 200 |  |
| Kiritimati, Kiribati | Kiritimati, KI | Fail | -  | - | 0 | 200 | No result |
| Montmartre, Paris | Montmartre, FR | Pass | Montmartre FR | Europe/Paris | 1 | 200 |  |
| Kreuzberg, Berlin | Kreuzberg, DE | Pass | Kreuzberg DE | Europe/Berlin | 1 | 200 |  |
| New Delhi India | New Delhi, IN | Pass | New Delhi IN | Asia/Kolkata | 1 | 200 |  |
| São Tomé | Sao Tome, ST | Pass | São Tomé ST | Africa/Sao_Tome | 10 | 200 |  |
| Ho Chi Minh City, Vietnam | Ho Chi Minh City, VN | Pass | Ho Chi Minh City VN | Asia/Ho_Chi_Minh | 1 | 200 |  |
| Auckland New Zealand | Auckland, NZ | Pass | Auckland NZ | Pacific/Auckland | 2 | 200 |  |
| São-Paulo | Sao Paulo, BR | Pass | São Paulo BR | America/Sao_Paulo | 10 | 200 |  |
| Reykjavik | Reykjavik, IS | Pass | Reykjavik IS | Atlantic/Reykjavik | 1 | 200 |  |
| Reykjavík | Reykjavik, IS | Pass | Reykjavik IS | Atlantic/Reykjavik | 1 | 200 |  |
| Nukualofa | Nukualofa, TO | Pass | Nuku‘alofa TO | Pacific/Tongatapu | 2 | 200 |  |
| Chatham Islands | Chatham Islands, NZ | Fail | -  | - | 0 | 200 | No result |

## Interpretation

47 of the 53 named targets matched. This is a curated regression matrix, not a global coverage estimate. Each alternate spelling is a separate query. The first direct provider checks returned no records for Al Azizia Doha, Al Azizia or Al Aziziyah. Al Aziziya returned a district in Iraq. No matching Qatar populated-place record was found in the city dataset or the inspected [GeoNames Qatar extract](https://download.geonames.org/export/dump/QA.zip). A similarly named mosque is not a neighbourhood. The verified alternative is Doha centre, ID 290030. Al Aziziya, Qatar returned no match and Al Azizia, Doha, Qatar offered Doha only. The app never chooses a returned place automatically. Al Waab and Bondi resolved to neighbourhood records 413259 and 2208290. Paris, Texas resolved to 4717560. Islands are not necessarily populated-place records. Neither Kiritimati nor Chatham Islands returned a supported result in this run.

## Automatic naming and environmental checks

Chrome used location permission overrides and public test points. The city-centre and regional tests returned Near Doha, Near Ar Rayyān, Near Bengaluru, Near London, Near Nairobi, Near Toronto, Near São Paulo and Near Sydney, each with the corresponding country. For the western Doha-area test point, the nearest supported name was Ar Rayyān. This does not establish district identity. Wānaka and an offshore Pacific point returned Current location. Manual Wānaka search succeeded. All these current-estimate calls returned readings, including the unnamed points. City naming and environmental availability are independent.

For the missing-data test, a London browser response had visibility replaced with null in an isolated test. The other live readings remained visible with a partial-data message. A separate simulated planning response returned insufficient forecast evidence. These are controlled scenarios. No naturally incomplete feed was established by this sample. Source data from [Open-Meteo](https://open-meteo.com/en/docs/geocoding-api) and [GeoNames](https://www.geonames.org/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Names, counts and comparison outcomes are extracted and summarized.
