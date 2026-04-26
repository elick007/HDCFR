# Two-Player One-Suit Mahjong

This package is migrated from `rlcard/games/mahjong_two_by_one`.

- Players: 2.
- Tiles: one suit, tiles 1 through 9, four copies each, 36 tiles total.
- Deal: dealer starts with 8 tiles, the other player starts with 7.
- Actions: discard a tile 1-9, draw, pong, gong, hu, zimo. The legacy `stand` action id is reserved for compatibility but is not emitted by the rules.
- Melds: ming-gong scores 2, jia-gong scores 1 and can be robbed, an-gong scores 2.
- Base hu: two melds and one pair in this shortened hand format.
- Fans include dui-dui-hu, men-qing, zhong-zhang, zi-mo, root, gong-shang-hua, gong-shang-pao, qiang-gong-hu, sao-di-hu, jin-gou-hu, hai-di-pao, tian-hu, di-hu, and jia-xin-5.
