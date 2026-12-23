
const menuItems = document.querySelectorAll(".menu-item");

const currentPage = window.location.pathname.split("/").pop();

menuItems.forEach(item => {

    const itemPage = item.getAttribute("href");

    if (itemPage === currentPage) {
        item.classList.add("active");
    } else {
        item.classList.remove("active");
    }

});
