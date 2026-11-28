let checkboxMain = document.querySelector("#checkboxMain");
let divSrtelkaMenu = document.querySelector("#strelkaMenuOp");
let PodMenuPh = document.querySelector('#PodMenuPh')
let PodMenu = document.querySelector("#PodMenu");
let chet = true;
let checkboxSubmenu1 = document.querySelector("#checkboxx");


checkboxSubmenu1.addEventListener('click', () =>{
    divSrtelkaMenu.classList.toggle('open');
    if(chet == true){
        divSrtelkaMenu.style.height = "135px";
        chet = false;
    }
    else{
        interval2 = setInterval(()=>{
            divSrtelkaMenu.style.height = "0px";
            clearInterval(interval2)
        }, 300);
        chet = true;
    }
});

const mobileMenu = window.matchMedia("(max-width: 767px)");
const desktopPreferences = document.querySelector('#rihgt > .site-preferences');
const desktopPreferencesAnchor = desktopPreferences.nextElementSibling;
const mobilePreferences = PodMenuPh.querySelector('.mobile-menu-preferences');
const menuViewport = window.visualViewport;
const menuHeader = document.querySelector("#MenuFixed");
const mobileSearch = document.querySelector("#menuPlaseForPoiskk");
const searchToggle = document.querySelector("#poisk");
let menuMode = null;
let menuFrame = 0;

function updateMenuViewport() {
    if (!mobileMenu.matches || !menuMode || menuFrame) return;
    menuFrame = requestAnimationFrame(() => {
        menuFrame = 0;
        if (!mobileMenu.matches || !menuMode) return;
        const viewport = menuViewport?.scale === 1 ? menuViewport : null;
        menuHeader.style.setProperty("--menu-viewport-height", (viewport?.height ?? innerHeight) + "px");
        menuHeader.style.setProperty("--menu-viewport-top", (viewport?.offsetTop ?? 0) + "px");
    });
}

function setMenu(mode) {
    const navigationOpen = mobileMenu.matches && mode === "navigation";
    const searchOpen = mobileMenu.matches && mode === "search";
    const desktopOpen = !mobileMenu.matches && Boolean(mode);
    if (!searchOpen && mobileSearch.contains(document.activeElement)) document.activeElement.blur();
    if (!desktopOpen && PodMenu.contains(document.activeElement)) document.activeElement.blur();

    menuMode = mode;
    checkboxMain.checked = navigationOpen || desktopOpen;
    checkboxMain.setAttribute("aria-expanded", String(checkboxMain.checked));
    searchToggle.setAttribute("aria-expanded", String(searchOpen || desktopOpen));
    menuHeader.classList.toggle("mobile-search-open", searchOpen);
    menuHeader.classList.toggle("mobile-navigation-open", navigationOpen);
    document.documentElement.classList.toggle("mobile-overlay-open", navigationOpen || searchOpen);
    PodMenuPh.inert = !navigationOpen;
    mobileSearch.inert = !searchOpen;
    PodMenu.inert = !desktopOpen;
    PodMenu.style.height = desktopOpen ? "360px" : "0px";
    updateMenuViewport();
}

checkboxMain.addEventListener("change", () => setMenu(checkboxMain.checked ? "navigation" : null));
searchToggle.addEventListener("click", () => {
    if (mobileMenu.matches) {
        setMenu(menuMode === "search" ? null : "search");
    } else if (!menuMode) {
        setMenu("search");
    }
});
function placePreferences() {
    if (mobileMenu.matches) mobilePreferences.append(desktopPreferences);
    else desktopPreferencesAnchor.before(desktopPreferences);
}

const closeMenuOnLayoutChange = () => {
    setMenu(null);
    placePreferences();
};
if (mobileMenu.addEventListener) mobileMenu.addEventListener("change", closeMenuOnLayoutChange);
else mobileMenu.addListener(closeMenuOnLayoutChange);
placePreferences();
menuViewport?.addEventListener("resize", updateMenuViewport);
menuViewport?.addEventListener("scroll", updateMenuViewport, { passive: true });
window.addEventListener("resize", updateMenuViewport);
window.addEventListener("pagehide", () => setMenu(null));

let HoverMenu2 = document.querySelector('#DivBraslets');
let HoverMenu5 = document.querySelector('#DivInstagram');

let MenuDiv2 = document.querySelector('#PodRBraslets');
let MenuDiv5 = document.querySelector('#PodRInstagram');

HoverMenu2.addEventListener('mouseover', () =>{
    let query = menuInp.value.trim();
    if (query.length == 0) {
        MenuDiv2.style.opacity = "1";
    }
})
HoverMenu2.addEventListener('mouseout', () =>{
    MenuDiv2.style.opacity = "0";
})

HoverMenu5.addEventListener('mouseover', () =>{
    let query = menuInp.value.trim();
    if (query.length == 0) {
        MenuDiv5.style.opacity = "1";
    }
})
HoverMenu5.addEventListener('mouseout', () =>{
    MenuDiv5.style.opacity = "0";
})

let menuInp = document.querySelector("#menuPoisk");
menuInp.form.addEventListener("submit", event => event.preventDefault());
let searchTimeout; // Переменная для задержки запроса

menuInp.addEventListener("input", () => {
    clearTimeout(searchTimeout);
    
    searchTimeout = setTimeout(() => {
        let menuDiv = document.querySelector("#menuPlaseForResult");
        let query = menuInp.value.trim();
        
        if (query.length == 0) {
            menuDiv.innerHTML = "";
            return;
        }

        fetch(`/search?query=${encodeURIComponent(query)}`)
            .then(response => response.json())
            .then(data => {
                if (menuInp.value.trim() !== query) return;
                menuDiv.innerHTML = "";

                if (data.length == 0) {
                    menuDiv.innerHTML = `<p>${escapeHTML(siteText('Ничего не найдено'))}</p>`;
                    return;
                }

                data.forEach(product => {
                    let productDiv = document.createElement("div");
                    productDiv.classList.add("menuProductDiv");
                    productDiv.innerHTML = `
                      <div class="product-card">
                        <a href="${productURL(product.slug)}" style="color: var(--black)">
                          <img src="${productImage(product.image)}" alt="${escapeHTML(product.name)}" class="product-imagee">
                          <p class="product-title-menu">${escapeHTML(product.name)}</p>
                          <div class="test">
                            <p class="product-price">${escapeHTML(product.price)}&#8376;</p>
                            <div class="DivInfo">
                              <img src="/static/icon/${document.documentElement.dataset.theme === 'dark' ? 'white' : 'black'}/sumka.png" data-icon="sumka.png" class="Con2Icon" alt="">
                              <p class="BthInfo"><ins>${escapeHTML(siteText('Подробнее'))}</ins></p>
                            </div>
                          </div>
                        </a>
                      </div>
                    `;
                    menuDiv.appendChild(productDiv);
                });
            })
            .catch(error => console.error("Ошибка запроса:", error));
    }, 300); // Задержка в 300 мс
});

let menuInpp = document.querySelector("#menuPoiskk");
let searchTimeoutt; // Переменная для задержки запроса

menuInpp.addEventListener("input", () => {
    clearTimeout(searchTimeoutt);
    
    searchTimeoutt = setTimeout(() => {
        let menuDivv = document.querySelector("#menuPlaseForResultt");
        let queryy = menuInpp.value.trim();
        
        if (queryy.length == 0) {
            menuDivv.innerHTML = "";
            return;
        }

        fetch(`/search?query=${encodeURIComponent(queryy)}`)
            .then(response => response.json())
            .then(data => {
                if (menuInpp.value.trim() !== queryy) return;
                menuDivv.innerHTML = "";

                if (data.length == 0) {
                    menuDivv.innerHTML = `<p>${escapeHTML(siteText('Ничего не найдено'))}</p>`;
                    return;
                }

                data.forEach(product => {
                    let productDiv = document.createElement("div");
                    productDiv.classList.add("menuProductDiv");
                    productDiv.innerHTML = `
                      <a href="${productURL(product.slug)}" style="color: var(--black)">
                        <div class="product-card">
                            <img src="${productImage(product.image)}" alt="${escapeHTML(product.name)}" class="product-imagee">
                            <p class="product-title">${escapeHTML(product.name)}</p>
                            <div class="test">
                                <p class="product-price">${escapeHTML(product.price)}&#8376;</p>
                                <div class="DivInfo">
                                    <img src="/static/icon/${document.documentElement.dataset.theme === 'dark' ? 'white' : 'black'}/sumka.png" class="Con2Icon" data-icon="sumka.png" alt="">
                                    <p class="BthInfo"><ins>${escapeHTML(siteText('Подробнее'))}</ins></p>
                                </div>
                            </div>
                        </div>
                      </a>
                    `;
                    menuDivv.appendChild(productDiv);
                });
            })
            .catch(error => console.error("Ошибка запроса:", error));
    }, 300); // Задержка в 300 мс
});

let phone = document.querySelector("#num");
phone.addEventListener("click", (e) => {
    e.preventDefault(); // Отменяем стандартное поведение
    
    window.location.href = "tel:87003360024";

    setTimeout(() => {
        window.location.href = "/";
    }, 1000);
})

let podPhone = document.querySelector("#Podnum");
podPhone.addEventListener("click", (e) => {
    e.preventDefault();

    window.location.href="tel:87003360024";

    setTimeout(() => {
        window.location.href="/";
    }, 1000);
})
