(() => {
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const hero = document.querySelector('#Con1Img');
    const startHero = () => hero.classList.add('is-ready');
    if (document.readyState === 'complete') startHero();
    else window.addEventListener('load', startHero, {once: true});

    const characteristics = document.querySelector('#Contener4');
    const scrollingBackground = window.matchMedia('(max-width: 767px), (hover: none) and (pointer: coarse)');
    let backgroundFrame;
    function scheduleBackground() {
        if (backgroundFrame || reducedMotion.matches || !scrollingBackground.matches) return;
        backgroundFrame = requestAnimationFrame(() => {
            backgroundFrame = undefined;
            const {top, height} = characteristics.getBoundingClientRect();
            if (top >= innerHeight || top + height <= 0) return;
            const progress = 2 * (top + height / 2 - innerHeight / 2) / (innerHeight + height);
            characteristics.style.setProperty('--characteristics-progress', progress.toFixed(3));
        });
    }
    window.addEventListener('scroll', scheduleBackground, {passive: true});
    window.addEventListener('resize', scheduleBackground);
    scheduleBackground();

    let back = document.querySelector("#con4galochkaBack"); 
    let lets = document.querySelector("#con4galochkaLet");

    let con4part = document.querySelector("#Con4Part1");

    lets.addEventListener("click", () => {
        let con4Width = con4part.offsetWidth;
        con4part.scrollLeft += con4Width - 14.45;
        back.style.pointerEvents= `none`;
        lets.style.pointerEvents= `none`;
        setTimeout(() => {
            back.style.pointerEvents= `all`;
            lets.style.pointerEvents= `all`;
        }, 400);
    })
    back.addEventListener("click", () => {
        let con4Width = con4part.offsetWidth;
        con4part.scrollLeft -= con4Width - 14.45;
        back.style.pointerEvents= `none`;
        lets.style.pointerEvents= `none`;
        setTimeout(() => {
            back.style.pointerEvents= `all`;
            lets.style.pointerEvents= `all`;
        }, 400);
    })

    let masFromCon4 = [
        {title: siteText("Комфорт"), info: siteText("Лёгкий и удобный, он не ощущается на запястье")},
        {title: siteText("Долговеч&shy;ность"), info: siteText("Мы используем качественные материалы")},
        {title: siteText("Минимализм"), info: siteText("Лаконичный дизайн, который подходит к любому образу")},
        {title: siteText("Символика"), info: siteText("Браслет — это больше, чем украшение")},
        {title: siteText("Надежность"), info: siteText("Каждый браслет создан с заботой")},
    ];

    function con4func(mas){
        con4part.innerHTML += 
        `
        <div class="Con4Divs" data-aos="fade-up" data-aos-delay="0">
          <h3 class="Con4Text Con4TextGl">${mas.title}</h3>
          <h4 class="Con4Text Con4TextVt">
            ${mas.info}
          </h4>
        </div>
        `;
    };

    masFromCon4.forEach((e)=>{
        con4func(e);
    })

    let masFromCon5 = [
        {title: siteText("Кулоны"), a_filter: "/braslety-na-niti", a_img: "/static/image/con5/img4.webp"},
        {title: siteText("Монетки"), a_filter: "/category/Монеточка", a_img: "/static/image/con5/img3.webp"},
        {title: siteText("Бегунки"), a_filter: "/category/Бегунок", a_img: "/static/image/con5/img1.webp"},
        {title: siteText("Колье"), a_filter: "/shop?filter=Колье", a_img: "/static/image/con5/img2.webp"}
        // {title: "Спортивных", a_filter: "/shop?filter=Спорт,Сила и успех,Минимализм и красота", a_img: "/static/image/productImgs/raketka/img2.webp"},
        // {title: "Пушистых", a_filter: "/shop?filter=Любовь к животным,Природа,Мир и свобода", a_img: "/static/image/productImgs/lapka/img1.webp"}
    ]

    function con5func(mas){
        let con5 = document.querySelector("#con5grid");
        con5.innerHTML += `
        <div class="con5Divs" data-aos="fade-up" data-aos-delay="100">
          <a href="${mas.a_filter}" class="con5divImgs">
            <p class="con5Text">${mas.title}</p>
            <img src="${mas.a_img}" class="con5Imgs">
          </a>
        </div>
        `
    }

    masFromCon5.forEach((e)=>{
        con5func(e);
    })

    const reviewTrack = document.querySelector("#con6wrapper");
    const reviews = reviewTrack.parentElement;
    if ("IntersectionObserver" in window) {
        let inView = false;
        function updateReviews() {
            const canAnimate = !reducedMotion.matches;
            reviews.classList.toggle("is-ready", canAnimate);
            reviewTrack.classList.toggle("is-playing", canAnimate && inView && !document.hidden);
        }

        const group = reviewTrack.firstElementChild;
        for (let copy = 0; copy < 2; copy++) {
            const repeat = group.cloneNode(true);
            repeat.classList.add("review-repeat");
            repeat.setAttribute("aria-hidden", "true");
            reviewTrack.append(repeat);
        }
        const observer = new IntersectionObserver(([entry]) => {
            inView = entry.isIntersecting;
            updateReviews();
        });
        observer.observe(reviews);
        document.addEventListener("visibilitychange", updateReviews);
        if (reducedMotion.addEventListener) reducedMotion.addEventListener("change", updateReviews);
        else reducedMotion.addListener(updateReviews);
        window.addEventListener("pageshow", updateReviews);
    }

    // Контейнер 3, логика кнопки ещё
    function con3(){
        if (window.innerWidth > 500){
            const moreBth = document.querySelector("#con3more");
            const moreCard = document.querySelectorAll(".con3invis");
            const moreCatalog = document.querySelector("#con3catalog");
            const moreCatalogDiv = document.querySelector("#con3catalogDiv");
        
            moreCard.forEach(e => {
                e.style.display = "none";
            });
            moreCatalog.style.display = "none";
            moreCatalogDiv.style.display = "none";

            moreBth.style.display = "flex";
        
            moreBth.addEventListener("click", ()=>{
                moreBth.style.display = "none";
            
                moreCard.forEach(e => {
                    e.style.display = "flex";
                })
                moreCatalog.style.display = "flex";
                moreCatalogDiv.style.display = "flex";
            })
        }
        else{
            const moreBth = document.querySelector("#con3more");
            const moreCard = document.querySelectorAll(".con3invis");
            const moreCatalog = document.querySelector("#con3catalog");
            const moreCatalogDiv = document.querySelector("#con3catalogDiv");
            moreBth.style.display = "none";
            moreCard.forEach(e => {
                if (e.nodeName != "A"){
                    e.style.display = "flex";
                }
            });
            moreCatalog.style.display = "flex";
            moreCatalogDiv.style.display = "flex";
        }
    }
    con3()

    window.addEventListener("resize", con3);
})();
