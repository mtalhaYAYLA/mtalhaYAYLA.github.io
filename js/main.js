'use strict';

(function ($) {

    /* Preloader: hide once the page is parsed, do not wait for remote images */
    $(function () {
        $(".loader").fadeOut();
        $("#preloder").fadeOut("slow");
    });

    /* Background images */
    $('.set-bg').each(function () {
        $(this).css('background-image', 'url("' + $(this).data('setbg') + '")');
    });

    /* Mobile navigation */
    $(".mobile-menu").slicknav({
        prependTo: '#mobile-menu-wrap',
        allowParentLinks: true
    });

    /* Social links + language toggle at the bottom of the mobile menu.
       i18n.js sets the button label. */
    $('#mobile-menu-wrap .slicknav_nav').append(
        '<li class="slicknav-extras">' +
          '<div class="slicknav-extras__social">' +
            '<a href="mailto:talha.muhammed.yayla@gmail.com" title="Email"><i class="fa fa-envelope"></i></a>' +
            '<a href="https://www.linkedin.com/in/muhammed-talha-yayla/" target="_blank" rel="noopener" title="LinkedIn"><i class="fa fa-linkedin"></i></a>' +
            '<a href="https://github.com/mtalhaYAYLA" target="_blank" rel="noopener" title="GitHub"><i class="fa fa-github"></i></a>' +
          '</div>' +
          '<button id="mobile-lang-toggle" class="lang-btn" onclick="toggleLang()">TR</button>' +
        '</li>'
    );

    /* A tap outside the open mobile menu, or Escape, closes it */
    $(document).on('click keydown', function (e) {
        if (e.type === 'keydown' ? e.key !== 'Escape' : $(e.target).closest('#mobile-menu-wrap').length) return;
        if ($('.slicknav_btn').hasClass('slicknav_open')) $('.mobile-menu').slicknav('close');
    });

    /* Copyright year */
    $('#year').text(new Date().getFullYear());

})(jQuery);
