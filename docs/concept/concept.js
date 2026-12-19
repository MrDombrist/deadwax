// concept helpers: ?theme=light|dark, covers by MusicBrainz id, photos per theme
(function () {
  const theme = new URLSearchParams(location.search).get("theme") || "dark";
  document.documentElement.dataset.theme = theme;

  const SK = "https://media.sketchfab.com/models/";
  window.RENDERS = {
    plx: SK + "147cd49228e24746a6a2b3c45440d989/thumbnails/b86a9509e12243069bd5a014a730b77a/6f94f6d0c4b74364bbd3e15fbdd2a97b.jpeg",
    tt300: SK + "3577a2a1a0c24218bd5d768beccf218e/thumbnails/6a68c19bbdfe481da75762d0773d5c0f/91bc138da1534dc2b06271543fbc7ed8.jpeg",
    dj1210: SK + "201817db6b0d45c29ead1b3b65b33b94/thumbnails/e15f1e5d2ce7483aa14e5f675d10c1ef/f3342568c3414a05a6d40a9cac94b6b2.jpeg",
    strat: SK + "15a37147641b4c1b963bb494b234593f/thumbnails/366a449318c24b14b856b3ecb06dcf7d/716a939b536440538cfd0f6c9da02941.jpeg",
    sg: SK + "2007af7561fe46958d1f7e92dff8a40d/thumbnails/e65731b143de4e79b8244b3c1cf78019/6aaea3a12a0c4f1f9188baa4926e022a.jpeg",
    lp: SK + "564fe72ec70e471282890b10b819076e/thumbnails/c28575bdbaf1449bbb824af889709fc4/fc1bd90c9cdb4702a14d57b371416b91.jpeg",
    lp2: SK + "d75216a52ff14a56aa40b6fec844ecd2/thumbnails/8663b76667884b9a9edca85507d1e2e3/82aa03926b5649f9a83c298dd5d80738.jpeg",
    western: SK + "044df4afd5bf442d8b0d71d80837557b/thumbnails/5c14da333815479bb071cf5339b5e128/02de20c46fae4178b6b25a001bcf1549.jpeg",
    concert: SK + "4eeb8f55c0de4521af948a343094baa4/thumbnails/cb51376d8361417da17a74076170b4ac/63a47aa37cff4e25a3343435a21a5bb4.jpeg",
  };

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-mb]").forEach((el) => {
      el.style.backgroundImage = `url(https://coverartarchive.org/release-group/${el.dataset.mb}/front-500)`;
    });
    document.querySelectorAll("[data-render]").forEach((el) => {
      const key = el.dataset[theme] || el.dataset.render;
      el.style.backgroundImage = `url(${window.RENDERS[key]})`;
    });
  });
})();
