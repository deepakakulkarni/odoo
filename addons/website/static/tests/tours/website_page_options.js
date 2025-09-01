import {
    changeOptionInPopover,
    clickOnEditAndWaitEditMode,
    clickOnSave,
    clickOnSnippet,
    registerWebsitePreviewTour,
} from '@website/js/tours/tour_utils';

const breadcrumb = { id: "o_page_breadcrumb", name: "Breadcrumb" };

registerWebsitePreviewTour('website_page_options', {
    url: '/',
    edition: true,
}, () => [
    ...clickOnSnippet({id: 'o_header_standard', name: 'Header'}),
    ...changeOptionInPopover("Header", "Header Position", "Over the content"),
    // It's important to test saving right after changing that option only as
    // this is why this test was made in the first place: the page was not
    // marked as dirty when that option was the only one that was changed.
    ...clickOnSave(),
    {
        content: "Check that the header is transparent",
        trigger: ':iframe #wrapwrap.o_header_overlay',
    },
    ...clickOnEditAndWaitEditMode(),
    ...clickOnSnippet({id: 'o_header_standard', name: 'Header'}),
    {
        content: "Open the color picker to change the backaground color of the header",
        trigger:"div[data-container-title='Header'] .hb-row-sublevel-2[data-label='Background'] button",
        run: "click",
    },
    {
        content: "Select the color black-600",
        trigger: ".popover button[data-color='600']",
        run: "click",
    },
    ...clickOnSave(),
    {
        content: "Check that the header is in black-600",
        trigger: ":iframe header#top.bg-600",
    },
    ...clickOnEditAndWaitEditMode(),
    ...clickOnSnippet({id: 'o_header_standard', name: 'Header'}),
    {
        content: "Open the color picker to change the text color of the header",
        trigger: "div[data-container-title='Header'] .hb-row-sublevel-2[data-label='Text Color'] button",
        run: "click",
    },
    {
        content: "Select the color red",
        trigger: ".popover button[data-color='#FF0000']",
        run: "click",
    },
    ...clickOnSave(),
    {
        content: "Check that text color of the header is in red",
        trigger: ':iframe header#top[style=" color: #ff0000;"]',
    },
    {
        content: "Enable the mobile view",
        trigger: ".o_mobile_preview > a",
        run: "click",
    },
    {
        content: "Check that text color of the navbar toggler icon is in red",
        trigger: ':iframe header#top [data-bs-toggle="offcanvas"] .navbar-toggler-icon',
        run: function () {
            if (getComputedStyle(this.anchor).color !== "rgb(255, 0, 0)") {
                console.error("The navbar toggler icon is not in red");
            }
        },
    },
    {
        content: "Disable the mobile view",
        trigger: ".o_mobile_preview > a",
        run: "click",
    },
    ...clickOnEditAndWaitEditMode(),
    ...clickOnSnippet({id: "o_header_standard", name: "Header"}),
    ...changeOptionInPopover("Header", "Header Position", "Hidden"),
    ...clickOnSave(),
    {
        content: "Check that the header is hidden",
        trigger: ':iframe #wrapwrap:has(header#top.d-none.o_snippet_invisible)',
    },
    ...clickOnEditAndWaitEditMode(),
    {
        content: "Click on 'header' in the invisible elements list",
        trigger: '.o_we_invisible_el_panel .o_we_invisible_entry',
        run: "click",
    },
    ...clickOnSnippet({id: 'o_footer', name: 'Footer'}),
    {
        content: "Click on the visibility toggle to change the visibility of the footer",
        trigger: "div[data-container-title='Footer'] div[data-label='Page Visibility'] div[data-action-id='setWebsiteFooterVisible'] input",
        run: "click",
    },
    ...clickOnSave(),
    {
        content: "Check that the header is hidden",
        trigger: ":iframe #wrapwrap:has(header#top.d-none.o_snippet_invisible)",
    },
    {
        content: "Check that the footer is hidden",
        trigger: ':iframe #wrapwrap:has(.o_footer.d-none.o_snippet_invisible)',
    },
]);

registerWebsitePreviewTour(
    "website_page_breadcrumb",
    {
        url: "/contactus",
        edition: false,
    },
    () => [
        {
            content: "Check Contact Us page is open",
            trigger: ":iframe html[data-view-xmlid='website.contactus']",
        },
        {
            content: "Click on Site Menu",
            trigger: "button[data-menu-xmlid='website.menu_site']",
            run: "click",
        },
        {
            content: "Click on Properties",
            trigger: "a[data-menu-xmlid='website.menu_page_properties']",
            run: "click",
        },
        {
            content: "Enable Parent Page Option",
            trigger: "div[name='has_parent_page'] input",
            run: "click",
        },
        {
            content: "Save the changes",
            trigger: "button.o_form_button_save",
            run: "click",
        },
        {
            content: "Check Breadcrumb is visible",
            trigger: ":iframe div[data-name='Breadcrumb']",
        },
        ...clickOnEditAndWaitEditMode(),
        ...clickOnSnippet(breadcrumb),
        ...changeOptionInPopover("Breadcrumb", "Breadcrumb Position", "Over the content"),
        ...clickOnSave(),
        {
            content: "Check breadcrumb is overlay",
            trigger: ":iframe main.o_breadcrumb_overlay",
        },
        ...clickOnEditAndWaitEditMode(),
        ...clickOnSnippet(breadcrumb),
        {
            content: "Open the background color picker for breadcrumb",
            trigger:
                "div[data-container-title='Breadcrumb'] .hb-row-sublevel-2[data-label='Background'] button",
            run: "click",
        },
        {
            content: "Select the color black 600",
            trigger: ".popover button[data-color='600']",
            run: "click",
        },
        ...clickOnSave(),
        {
            content: "Check breadcrumb background color is black 600",
            trigger: ":iframe .o_page_breadcrumb.bg-600",
        },
        ...clickOnEditAndWaitEditMode(),
        ...clickOnSnippet(breadcrumb),
        {
            content: "Open the text color picker for breadcrumb",
            trigger:
                "div[data-container-title='Breadcrumb'] .hb-row-sublevel-2[data-label='Text Color'] button",
            run: "click",
        },
        {
            content: "Select the color red",
            trigger: ".popover button[data-color='#FF0000']",
            run: "click",
        },
        ...clickOnSave(),
        {
            content: "Check breadcrumb text color is red",
            trigger: ':iframe .o_page_breadcrumb[style*="color: #ff0000;"]',
        },
        ...clickOnEditAndWaitEditMode(),
        ...clickOnSnippet(breadcrumb),
        ...changeOptionInPopover("Breadcrumb", "Breadcrumb Position", "Hidden"),
        ...clickOnSave(),
        {
            content: "Check that the breadcrumb is hidden",
            trigger: ":iframe main:has(div.o_page_breadcrumb.d-none.o_snippet_invisible)",
        },
        ...clickOnEditAndWaitEditMode(),
        {
            content: "Click on 'breadcrumb' in the invisible elements list",
            trigger: ".o_we_invisible_el_panel .o_we_invisible_entry",
            run: "click",
        },
    ]
);
