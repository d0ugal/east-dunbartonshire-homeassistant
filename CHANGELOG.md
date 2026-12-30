# Changelog

## [0.12.0](https://github.com/d0ugal/east-dunbartonshire-homeassistant/compare/v0.11.0...v0.12.0) (2026-12-30)


### ⚠ BREAKING CHANGES

* The `date_modified` attribute of planning applications is now `validated`, and `url` opens the council's weekly list. New applications appear weekly.

### Features

* read planning applications from the weekly list ([a17ae6b](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/a17ae6b276886b2189fc97c7387c91beee771b1f))


### Bug Fixes

* cope with empty fields and too many planning applications ([cc29caf](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/cc29caf5c2467bce63a9fe5e3a55628136d18b71))


### Documentation

* say that planning applications are not working ([9c14161](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/9c14161d4e928886f6d2e9dbf6b63a33a5361e8d))

## [0.11.0](https://github.com/d0ugal/east-dunbartonshire-homeassistant/compare/v0.10.0...v0.11.0) (2026-12-29)


### ⚠ BREAKING CHANGES

* The Road closures calendar has been removed. The Scottish Road Works integration (https://github.com/d0ugal/scottish-road-works-homeassistant) covers road works near a postcode, using the national register.

### Features

* remove the road closures calendar ([70b0f48](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/70b0f4869b1e27c493111bfca8888f938754591c))


### Reverts

* feat: remind people to buy a garden waste permit ([d74beb8](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/d74beb8dbe2b174e3ef33a4a7616c5ff51fe379e))

## [0.10.0](https://github.com/d0ugal/east-dunbartonshire-homeassistant/compare/v0.9.0...v0.10.0) (2026-12-29)


### Features

* remind people to buy a garden waste permit ([feb1539](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/feb1539ca57ebb0c716bb7b8acc637897eb25372))

## [0.9.0](https://github.com/d0ugal/east-dunbartonshire-homeassistant/compare/v0.8.0...v0.9.0) (2026-12-29)


### Features

* add a blueprint for new planning applications ([4d358ec](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/4d358ec9b6e1ddb2d48653919f5c42fc2aac3523))
* add an event for new planning applications ([71b6e25](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/71b6e257dd64a1633cefbed810871a7500547277))
* change the property and planning search radius after setup ([c5b5e50](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/c5b5e503d60d9ff1e6d66ae4f9ea75233a6607cd))


### Bug Fixes

* **deps:** update dependency habluetooth to v10 ([#165](https://github.com/d0ugal/east-dunbartonshire-homeassistant/issues/165)) ([50618d2](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/50618d2864869e7db785534704b4c112bc2528a3))
* keep council-wide data updating when the first address is removed ([82a4964](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/82a4964a7f11c65a792591dbc4db9a934734ff37))
* link to this repository from Home Assistant ([6b11834](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/6b11834514d7a3f503e22289330fd53c11ca1f65))
* stop using a deprecated way to read planning dates ([b0b5f96](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/b0b5f966076a88a08dc708b7c0b77500e99f3f95))
* use the icon size that Home Assistant expects ([67fb8e9](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/67fb8e969aa2bd398bad60d2dee967143f9a31ff))


### Documentation

* rewrite the README and track the integration quality scale ([41b3461](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/41b3461905c6b441e72b245f82c494d306cc4517))

## [0.8.0](https://github.com/d0ugal/east-dunbartonshire-homeassistant/compare/v0.7.0...v0.8.0) (2026-12-29)


### Features

* show air quality readings with a DAQI unit ([3581c4a](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/3581c4a2f86fcb40c830d00cfa11e733c325fecd))

## [0.7.0](https://github.com/d0ugal/east-dunbartonshire-homeassistant/compare/v0.6.0...v0.7.0) (2026-12-29)


### Features

* add a calendar of road closures ([43398a8](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/43398a8ab4a60479b90076feb0ba1a98c58a3729)), refs [#122](https://github.com/d0ugal/east-dunbartonshire-homeassistant/issues/122)
* add air quality sensors for the council's monitoring sites ([a5a01f9](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/a5a01f90923ccd63d55ae47b8cf6227d913b2d62)), refs [#125](https://github.com/d0ugal/east-dunbartonshire-homeassistant/issues/125)
* add blueprints for bin days, school days and gritting ([930b93c](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/930b93c6fc9fc194e3cf16dfa1c853ee1e2aff0b)), refs [#135](https://github.com/d0ugal/east-dunbartonshire-homeassistant/issues/135)

## [0.6.0](https://github.com/d0ugal/east-dunbartonshire-homeassistant/compare/v0.5.0...v0.6.0) (2026-12-29)


### Features

* add the council's daily gritting action and forecast ([fc2a724](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/fc2a724a8e823cf8f111fc1251a9bf29de03d5c1))


### Bug Fixes

* add council-wide entities once when several addresses are set up ([3203a07](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/3203a07e0d4c06573d383f2bfd6d65402255908b)), refs [#147](https://github.com/d0ugal/east-dunbartonshire-homeassistant/issues/147)

## [0.5.0](https://github.com/d0ugal/east-dunbartonshire-homeassistant/compare/v0.4.0...v0.5.0) (2026-12-29)


### Features

* add diagnostics without personal details ([c233e8e](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/c233e8e1e84fe76d1ab61311e1032fa74308dca5)), refs [#119](https://github.com/d0ugal/east-dunbartonshire-homeassistant/issues/119)
* add school day and next school break sensors ([52cfd86](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/52cfd864bb97abca90fd2f341acf9e1466cc16ec))
* let users name the property instead of using its address ([a5fff7a](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/a5fff7a0773b2d076659f1c87da8763a9cd6b59d))


### Bug Fixes

* **deps:** update aiohttp to 3.14.5 for security fixes ([b4d21d7](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/b4d21d7313cc02032623c1f0b6a6995e5e27fc8c))
* fetch planning applications in the background ([e4f898b](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/e4f898be9a25286fe1a3e7a61a7fb80f5f56fb85))
* keep personal details out of error messages ([4edefdf](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/4edefdff39e374ce3542b63be92b0c2bf843b830))
* keep showing known bin dates while the council website is unavailable ([0002e8f](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/0002e8f8d5c7372f4e7123c130e73e9879b43781))
* remove map pins for planning applications that are no longer listed ([df1e5aa](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/df1e5aa446e5c32fb714a507e4b33e2c1d319cf8))
* retry a failed council website fetch after an hour ([2ec5cc4](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/2ec5cc42c7aa31242e2c0eb9992646694a64e275))
* stop re-creating every planning map pin on each update ([74cc77a](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/74cc77a7f4b8d67bc03d57ab7c96be2998ff547c))
* stop sending the exact home location when searching for planning applications ([09c1894](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/09c1894de6b4c7885cf118615c99f5dadc335d7b))
* treat council responses without usable data as failed fetches ([fd26a50](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/fd26a505ab01fcbfc70c70f9a5d3955993691665)), refs [#120](https://github.com/d0ugal/east-dunbartonshire-homeassistant/issues/120)
* treat school holidays as whole breaks ([458795e](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/458795e76d91a48ce6f29e036c636408cb2445b5))

## [0.4.0](https://github.com/d0ugal/east-dunbartonshire-homeassistant/compare/v0.3.5...v0.4.0) (2026-12-29)


### Features

* add a bin collection today binary sensor ([9ff9086](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/9ff9086ab0c1484923177b4311dfb290f317072e))


### Bug Fixes

* recalculate date-based states at local midnight ([b4db388](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/b4db388f61b8b22f2b8a2955f7b6631fde8d56d2))

## [0.3.5](https://github.com/d0ugal/east-dunbartonshire-homeassistant/compare/v0.3.4...v0.3.5) (2026-10-20)


### Bug Fixes

* don't fail setup when planning or school holiday data is unavailable ([41bc7d6](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/41bc7d61be6954556bc3b9c3f7893fae0fa01717))

## [0.3.4](https://github.com/d0ugal/east-dunbartonshire-homeassistant/compare/v0.3.3...v0.3.4) (2026-04-23)


### Bug Fixes

* add blank line between import blocks for ruff I001 ([2a22cfb](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/2a22cfbbab3e0f192625e378d32bb24775ca82fe))
* update integration test to match current single-council coordinator ([a6ab440](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/a6ab44066b2341216294349c75ab0059678e988a))

## [0.3.3](https://github.com/d0ugal/east-dunbartonshire-homeassistant/compare/v0.3.2...v0.3.3) (2026-04-22)


### Bug Fixes

* add BINARY_SENSOR and GEO_LOCATION to _Platform stub ([4812eca](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/4812ecac71266b15185ad8111e264f880d6908d4))
* restore blank line between stdlib and local imports ([312f5b6](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/312f5b625e1995be65af0a670305284097ab6fd4))

## [0.3.2](https://github.com/d0ugal/east-dunbartonshire-homeassistant/compare/v0.3.1...v0.3.2) (2026-04-21)


### Bug Fixes

* apply ruff formatting ([9e324ae](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/9e324ae988430ae421483c00c3fb6429fa6451a9))
* extract cutoff_ms to avoid ruff line-length violation ([0f195e9](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/0f195e95a568d0d3de62b2cb21223a1cef050721))
* filter planning applications to last 90 days via DATEMODIFIED ([5d2e0a3](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/5d2e0a35d7bee98cfc0d154859cb52eeb3bebdf2))
* use datetime.UTC alias (UP017) ([6dda37b](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/6dda37b554215ed413703a9924bb5fc74d927171))


### Documentation

* add example planning application automations to README ([6bc1d91](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/6bc1d9178e5143cdf0ea2f236cffe28128192954))
* add planning applications and geo location to README ([7783533](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/7783533b24dfd6dddd690d2e9f41f20d0e31be75))

## [0.3.1](https://github.com/d0ugal/east-dunbartonshire-homeassistant/compare/v0.3.0...v0.3.1) (2026-04-21)


### Bug Fixes

* add brown and blue bin types to BIN_TYPES ([fb5df9a](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/fb5df9a993d4415cf36b5025c84205f2c98bc6cb))

## [0.3.0](https://github.com/d0ugal/east-dunbartonshire-homeassistant/compare/v0.2.0...v0.3.0) (2026-04-21)


### Features

* planning application map pins via geo_location platform ([2b9535d](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/2b9535dfd54de58a1330f3cd9e55d6206e6e092e))


### Bug Fixes

* ruff format - collapse expressions that fit on one line ([f7aaadd](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/f7aaaddbd05b6040942a9eac66115adf3cd86e84))

## [0.2.0](https://github.com/d0ugal/east-dunbartonshire-homeassistant/compare/v0.1.0...v0.2.0) (2026-04-21)


### Features

* add daily integration tests against live council websites ([f2f5a9a](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/f2f5a9a2bb93345fa29412668e30d8bd27430b18))
* add school holidays calendars, binary sensors, and years sensor ([fb24786](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/fb247861d323a39181d79b25d2ab1567dcae3514))
* planning applications sensor with proximity filtering ([0e7e368](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/0e7e368a4a728a1717c0ae5e64f0a4191be7965e))
* rename scottish_bins to uk_bins throughout ([7ce217b](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/7ce217b19c01096b97d84343c16e72f5489f0bc1))
* rename to east_dunbartonshire, broaden scope beyond bins ([8b4432d](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/8b4432da21ae3b3290beb214a3a1e09de754e4e5))


### Bug Fixes

* add issues:write permission to integration test workflow ([57af8df](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/57af8df003f68bc6bd92ef3618da4f9d8cb57e71))
* remove invalid content_in_root field from hacs.json ([9523c92](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/9523c92467077bdfcbf9d45ef6e1e7c85c2d1c9e))
* replace placeholder icon with East Dunbartonshire Council logo ([1abd46b](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/1abd46b90b87ce5f4a632d9a90b0fb686fa667e7))
* west lothian JSON-RPC unwrap, GOSSForms user-agent, better test postcodes ([3d67672](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/3d67672873e928814a39888890e6de51ae96657d))


### Documentation

* update README for UK scope ([a1b25f0](https://github.com/d0ugal/east-dunbartonshire-homeassistant/commit/a1b25f00ba10b9dd9509cb8421cc75e51231d4bd))

## [0.1.0](https://github.com/d0ugal/scottish-bins-homeassistant/compare/v0.0.1...v0.1.0) (2026-04-20)


### Features

* add East Renfrewshire and South Ayrshire council support ([811f266](https://github.com/d0ugal/scottish-bins-homeassistant/commit/811f26646354e7e0e3a083f51aac10dc2d624676))
* add Falkirk council support; add council table to README ([e0d5005](https://github.com/d0ugal/scottish-bins-homeassistant/commit/e0d5005e2382b66217d2717a29ccb064ee66032b))
* add North Ayrshire and West Lothian council support ([9b9103f](https://github.com/d0ugal/scottish-bins-homeassistant/commit/9b9103f2b44874a95d7cdf5d774e2dd0a12de494))


### Bug Fixes

* move imports to top of test file, remove unused BinCollection import ([485e7b2](https://github.com/d0ugal/scottish-bins-homeassistant/commit/485e7b2bc2c0f00377b0d4e07f0ccf9f52ae18ac))


### Documentation

* add council implementation notes ([e995f81](https://github.com/d0ugal/scottish-bins-homeassistant/commit/e995f81c4351da83b71797c3d360ec6288711992))
