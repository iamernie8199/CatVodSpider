var rule = {
    title: 'JAVXX',
    host: 'https://123av.com',
    url: 'https://123av.com/cn/fyclass?page=fypage',
    searchUrl: 'https://123av.com/cn/search?keyword=**&page=fypage',
    searchable: 2,
    quickSearch: 0,
    filterable: 0,
    headers: {
        'User-Agent': 'MOBILE_UA'
    },
    timeout: 5000,
    // 站方已把分類寫死在導覽列（.nav 下拉選單的連結沒有獨立外層包裝，
    // class_parse 抓不到逐條分類），改用 class_name / class_url 寫死分類。
    // 全部 7 個分類皆已實測：每頁 12 張卡片。
    class_name: '全部作品&新发布&最近添加&热门&有码&无码&无码泄露',
    class_url: 'all&new&recent&hot&censored&uncensored&uncensored-leaked',
    cate_exclude: '类别|女演员|制作商|系列|SIRO|LUXU|200GANA|PRESTIGE PREMIUM|ORECO|S-CUTE|ARA|390JAC|328HMDN|FC2|HEYZO|1pondo|Caribbeancom|Caribbeancompr|10musume|Pacopacomama|C0930|H0930|H4610|Tokyo Hot|XXX AV|GACHIG',
    play_parse: true,
    lazy: "js:\n  input = { parse: 1, url: input, js: '' };",
    double: true,
    // 首頁有 2 個 .grid 區塊（新发布 / 最近添加），雙層定位：.grid → .card
    推荐: '.grid;.card;.card__title a&&Text;.card__img&&src;.card__meta&&Text;.card__link&&href;.card__meta&&Text',
    // 列表卡片：.grid > .card；標題 .card__title a、圖片 .card__img、描述 .card__meta、連結 .card__link
    一级: '.grid&&.card;.card__title a&&Text;.card__img&&src;.card__meta&&Text;.card__link&&href',
    二级: '*',
    搜索: '*',
}
