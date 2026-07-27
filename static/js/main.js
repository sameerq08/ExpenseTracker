// main.js — students will add JavaScript here as features are built

(function () {
    var openBtn = document.getElementById('how-it-works-btn');
    var modal = document.getElementById('how-it-works-modal');
    var closeBtn = document.getElementById('how-it-works-close');
    var iframe = document.getElementById('how-it-works-iframe');

    if (!openBtn || !modal || !closeBtn || !iframe) return;

    var videoSrc = 'https://www.youtube.com/embed/4sAmpcSOVEw?autoplay=1';

    function openModal() {
        iframe.src = videoSrc;
        modal.hidden = false;
    }

    function closeModal() {
        modal.hidden = true;
        iframe.src = '';
    }

    openBtn.addEventListener('click', openModal);
    closeBtn.addEventListener('click', closeModal);

    modal.addEventListener('click', function (e) {
        if (e.target === modal) closeModal();
    });
})();
