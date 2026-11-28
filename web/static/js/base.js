// Объявление всех элементов
let MainContener = document.querySelector('#Body');
let menu = document.querySelector("#MenuFixed");
const footerBlock = document.querySelector('.ContenerLast');

window.addEventListener("pageshow", function (event) {
    if (event.persisted) {
        window.location.reload();
    }
});

// То что делается сразу при загрузке страницы
document.addEventListener("DOMContentLoaded", () => {
    Loader();
});

// То что делается сразу при загрузке страницы
function Loader() {
    // Добавляем события только один раз
    if (!window.__eventsAdded) {
        window.addEventListener('resize', updateSecondBlockPosition);

        window.__eventsAdded = true;
    }

    // Создаём observer только один раз
    if (!window.__observerAdded) {
        const observer = new MutationObserver(updateSecondBlockPosition);
        observer.observe(MainContener, { attributes: true, childList: true, subtree: true });
        window.__observerAdded = true;
    }

    // Основная логика
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) menu.classList.add('visible');
    else requestAnimationFrame(() => requestAnimationFrame(() => {
        if (!document.body.classList.contains('page-leaving')) menu.classList.add('visible');
    }));
    updateSecondBlockPosition();


    const aosScript = document.querySelector('#aos-script');
    if (window.AOS) window.AOS.init();
    else aosScript?.addEventListener('load', () => window.AOS?.init(), { once: true });
}


// Скрыть меню, основной контейнер и футер
function inShowPage(){
    setMenu(null);
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    let menu = document.querySelector("#MenuFixed");
    fadePage();
    menu.classList.remove("visible");
    menu.classList.add("hidden");
}

// Цепляется футер к экрану или нет, смотря на высоту экрана
function updateSecondBlockPosition() {
    const firstBlockHeight = MainContener.offsetHeight; // Высота контейнера
    const footerBlockHeight = footerBlock.offsetHeight; // Высота футера
    const displayBlockHeight = window.innerHeight
    
    if (displayBlockHeight - footerBlockHeight > firstBlockHeight) {
        footerBlock.style.position = 'fixed';
        footerBlock.style.bottom = '0';
        footerBlock.style.left = '0';
        footerBlock.style.right = '0';
    } else {
        footerBlock.style.position = 'relative';
        footerBlock.style.bottom = 'auto';
    }    
}

// УВЕДОМЛЕНИЯ
const toast = document.getElementById('divMessegeBox');
let messageQueue = [];
let isMessageShowing = false;
// Создание и добавление в очередь уведомлений
function showToast(text, timeForLoad = 10, timeForLook=2500) {
    messageQueue.push({text, timeForLoad, timeForLook});
    if (!isMessageShowing) { // Если сейчас не показывается, то функция 
        processQueue();
    }
}
// Показ уведомления
function processQueue() {
    if (messageQueue.length === 0) { // если очереди нет, то отмена функции 
        isMessageShowing = false;
        return;
    }
    
    isMessageShowing = true;
    const {text, timeForLoad, timeForLook} = messageQueue.shift();
    toast.style.position = `fixed`;
    toast.style.display = `block`;
    
    message = document.createElement('div')
    message.style.opacity = "0";
    message.style.transform = `translateX(400px)`;
    message.style.transition = `opacity 0.5s ease-in-out, transform 0.5s ease-in-out`;
    message.innerHTML = `
    <div class="message">
    <h3>${escapeHTML(text)}</h3>
    </div>`;
    
    toast.appendChild(message)
    setTimeout(() => {
        message.style.opacity = `1`;
        message.style.transform = `translateX(0px)`;
    }, timeForLoad);
    
    // Прячем и удаляем сообщение
    
    setTimeout(() => {
        message.style.opacity = '0';
        message.style.transform = `translateX(400px)`;
        
        setTimeout(() => {
            toast.style.display = `none`;
            message.remove();
            processQueue();
        }, 500);
    }, timeForLook + timeForLoad);
}

// Выводить меседж боксы с помощью flash and flask
let messages = document.querySelectorAll(".message-box");
messages.forEach(message => {
    showToast(message.textContent);
});
