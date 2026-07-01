from dataclasses import dataclass


@dataclass(frozen=True)
class WeChatSelectors:
    """Central location for WeChat editor selectors.

    Selectors below have been verified against the current WeChat Official
    Account editor (`media/appmsg_edit_v2_gray.html`, 2026-07-01 snapshot of
    a personal subscription account). They must be tuned again if WeChat
    ships a new editor shell.
    """

    home_url: str = "https://mp.weixin.qq.com/"
    editor_entry_url: str = "https://mp.weixin.qq.com/"
    editor_url_template: str = (
        "https://mp.weixin.qq.com/cgi-bin/appmsg"
        "?t=media/appmsg_edit_v2&action=edit&isNew=1&type=77"
        "&createType=0&token={token}&lang=zh_CN"
    )

    title_editor_overlay: str = (
        "div.title-editor__input div.ProseMirror[contenteditable='true']"
    )
    title_input_hidden: str = "textarea#title[name='title']"

    summary_input: str = "textarea#js_description[name='digest']"

    body_editor_content: str = (
        "#edui1_iframeholder div.ProseMirror[contenteditable='true']"
    )

    cover_uploader: str = "input[type='file'][name*='cover']"
    # Image insertion in the current personal-subscription editor is a
    # two-stage flow: click the toolbar image button to open a modal, then
    # feed a file into the actual `<input type=file>`. The modal input's
    # attributes vary by editor version, so we try several selectors in
    # order; the first one that matches wins.
    image_toolbar_button: str = (
        "div.edui-btn-image, i.edui-btn-image, span.js_editor_insertimage"
    )
    image_uploader_candidates: tuple[str, ...] = (
        "input.js_upload_file[type='file']",
        "input[type='file'][name*='upload_file']",
        "input[type='file'][name*='image']",
        "input[type='file'][accept*='image']",
    )
    # On the personal subscription editor, "confirm" appears as either a
    # localized text button ("确定" / "下一步" / "插入") or one of several
    # WeUI class variants. The runtime iterates through the tuple and picks
    # the first candidate that is visible and clickable.
    image_modal_confirm_candidates: tuple[str, ...] = (
        "div.weui-desktop-dialog__ft button.weui-desktop-btn_primary:not([disabled])",
        "div.weui-desktop-dialog__ft button.weui-desktop-btn_primary",
        "button.js_dialog_confirm",
        "div.weui-desktop-picker__btn button.weui-desktop-btn_primary",
        ".weui-desktop-dialog button:has-text(\"下一步\")",
        ".weui-desktop-dialog button:has-text(\"确定\")",
        ".weui-desktop-dialog button:has-text(\"插入\")",
        "button:has-text(\"下一步\")",
        "button:has-text(\"确定\")",
        "button:has-text(\"插入\")",
    )
    # Once the upload finishes, the modal renders a thumbnail grid. On some
    # editor builds a thumbnail must be explicitly selected before "确定"
    # becomes enabled. These selectors match either the freshly-uploaded
    # tile or the first available tile as a fallback.
    image_modal_thumbnail_candidates: tuple[str, ...] = (
        "div.weui-desktop-mass-media__item.selected",
        "div.weui-desktop-mass-media__item img",
        "div.weui-desktop-img-picker__item img",
        "div.js_image_item img",
        "li.js_img_item img",
    )
    image_modal_wait_seconds: float = 12.0

    save_draft_button: str = "#js_submit button"
    save_draft_success_toast: str = "#js_save_success"
    save_draft_success_text: str = (
        "text=/保存成功|已保存|草稿保存成功|保存草稿成功/"
    )
    save_draft_url_marker: str = "appmsgid="
    save_draft_wait_seconds: float = 8.0

    login_indicator: str = "text=请重新登录"
    logged_in_indicator: str = (
        "text=/新的创作|写文章|草稿箱|图文消息/"
    )


DEFAULT_SELECTORS = WeChatSelectors()
