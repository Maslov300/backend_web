for (const image of document.querySelectorAll('.rgz-cover img')) {
    const hideUnavailableCover = () => {
        if (image.naturalWidth < 2) {
            image.hidden = true;
        }
    };
    if (image.complete) {
        hideUnavailableCover();
    } else {
        image.addEventListener('load', hideUnavailableCover, { once: true });
        image.addEventListener('error', hideUnavailableCover, { once: true });
    }
}
