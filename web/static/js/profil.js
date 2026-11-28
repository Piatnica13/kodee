const profilePanels = document.querySelectorAll('[data-profile-panel]');
const profileWelcome = document.querySelector('#ProfilTop');
const formToAddAddresses = document.querySelector('#ProfilAddSplit');
const bthAddAddresses = document.querySelector('#ProfilBthAddAdd');

function showProfilePanel(tab) {
    profilePanels.forEach(panel => { panel.hidden = panel.dataset.profilePanel !== tab; });
    profileWelcome.hidden = tab !== 'profile';

    const url = new URL(location.href);
    if (tab === 'favorites') url.searchParams.set('tab', 'favorites');
    else url.searchParams.delete('tab');
    if (url.href !== location.href) history.replaceState(history.state, '', url);
}

document.querySelectorAll('[data-profile-target]').forEach(control => {
    const select = () => showProfilePanel(control.dataset.profileTarget);
    control.addEventListener('click', select);
    control.addEventListener('keydown', event => {
        if (event.key !== 'Enter' && event.key !== ' ') return;
        event.preventDefault();
        select();
    });
});

if (sessionStorage.getItem('needAddressCheck') === 'true') {
    sessionStorage.removeItem('needAddressCheck');
    if (!new URLSearchParams(location.search).has('tab')) showProfilePanel('address');
}

bthAddAddresses.addEventListener("click", () => {
    bthAddAddresses.style.opacity = "0";
    formToAddAddresses.style.display = "grid";
    setTimeout(() => {
        formToAddAddresses.style.opacity = "1";
        bthAddAddresses.style.display = "none";
    }, 300);
})

let buttonSave = document.querySelector("#ProfilDivButtonAdd");
let deletedAddresses = [];

function showButton() {
        buttonSave.style.display = "flex";
        setTimeout(() => {
            buttonSave.style.opacity = "1";
        }, 1);
}

function markForDeletion(addressId) {
    
    let addressElement = document.getElementById(`address-${addressId}`);
    
    if (addressElement) {
        addressElement.remove();

        if (!deletedAddresses.includes(addressId)) {
            deletedAddresses.push(addressId);
        }

        let hiddenInput = document.getElementById("deletedAddresses");
        if (hiddenInput) {
            hiddenInput.value = deletedAddresses.join(",");
        } else {
            console.error("Скрытое поле deletedAddresses не найдено!");
        }

        showButton();
    } else {
        console.error(`Элемент #address-${addressId} не найден!`);
    }
}
document.querySelectorAll('[data-address-choice]').forEach(input => input.addEventListener('change', showButton));
document.querySelectorAll('[data-delete-address]').forEach(button => button.addEventListener('click', () => markForDeletion(Number(button.dataset.deleteAddress))));
