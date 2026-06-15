import maya.cmds as cmds


def ensure_display_affected():
    """Enable Maya's Display Affected viewport preference."""
    try:
        if not cmds.displayPref(q=True, displayAffected=True):
            cmds.displayPref(displayAffected=True)
            print("Display Affected (History Highlight) is now: True")
    except Exception:
        pass


def center_window_on_main_screen(window_name, activate=True):
    """Move a Maya window to the screen that contains Maya's main window."""
    qt = _qt_modules()
    if qt is None:
        return _cmds_window_fallback(window_name)

    omui, QtWidgets, _QtCore, _QtGui, wrap_instance = qt
    widget = _find_maya_widget(omui, QtWidgets, wrap_instance, window_name)
    if widget is None:
        return _cmds_window_fallback(window_name)

    screen = _main_maya_screen(omui, QtWidgets, wrap_instance)
    moved = _center_widget(widget, screen, activate=activate)
    if not moved:
        return _cmds_window_fallback(window_name)
    return True


def center_current_window_on_main_screen(*_args):
    """Center the currently active Maya/Qt window on Maya's main screen."""
    qt = _qt_modules()
    if qt is None:
        return False

    omui, QtWidgets, _QtCore, _QtGui, wrap_instance = qt
    app = QtWidgets.QApplication.instance()
    if app is None:
        return False

    widget = app.activeWindow()
    if widget is None:
        widget = _main_window_widget(omui, QtWidgets, wrap_instance)
    if widget is None:
        return False

    screen = _main_maya_screen(omui, QtWidgets, wrap_instance)
    return _center_widget(widget, screen, activate=True)


def center_visible_windows_on_main_screen(only_outside=True):
    """Pull visible Maya floating windows back to Maya's main screen."""
    qt = _qt_modules()
    if qt is None:
        return 0

    omui, QtWidgets, QtCore, _QtGui, wrap_instance = qt
    app = QtWidgets.QApplication.instance()
    if app is None:
        return 0

    main_window = _main_window_widget(omui, QtWidgets, wrap_instance)
    screen = _main_maya_screen(omui, QtWidgets, wrap_instance)
    geometry = screen.availableGeometry() if screen is not None else None
    moved = 0

    for widget in app.topLevelWidgets():
        if _skip_top_level_widget(widget, main_window, QtCore):
            continue
        if only_outside and geometry is not None:
            try:
                if geometry.contains(widget.frameGeometry().center()):
                    continue
            except Exception:
                pass
        if _center_widget(widget, screen, activate=False):
            moved += 1

    print("Centered {0} Maya window(s) on the main screen.".format(moved))
    return moved


def _qt_modules():
    try:
        from maya import OpenMayaUI as omui
        try:
            from PySide6 import QtWidgets, QtCore, QtGui
            from shiboken6 import wrapInstance
        except ImportError:
            from PySide2 import QtWidgets, QtCore, QtGui
            from shiboken2 import wrapInstance
    except Exception:
        return None
    return omui, QtWidgets, QtCore, QtGui, wrapInstance


def _find_maya_widget(omui, QtWidgets, wrap_instance, name):
    ptr = None
    for finder in (
        omui.MQtUtil.findWindow,
        omui.MQtUtil.findControl,
        omui.MQtUtil.findLayout,
    ):
        try:
            ptr = finder(name)
        except Exception:
            ptr = None
        if ptr is not None:
            break

    if ptr is None:
        return None

    try:
        return wrap_instance(int(ptr), QtWidgets.QWidget)
    except Exception:
        return None


def _main_window_widget(omui, QtWidgets, wrap_instance):
    try:
        ptr = omui.MQtUtil.mainWindow()
    except Exception:
        ptr = None
    if ptr is None:
        return None
    try:
        return wrap_instance(int(ptr), QtWidgets.QWidget)
    except Exception:
        return None


def _main_maya_screen(omui, QtWidgets, wrap_instance):
    app = QtWidgets.QApplication.instance()
    main_window = _main_window_widget(omui, QtWidgets, wrap_instance)
    if main_window is not None:
        try:
            handle = main_window.windowHandle()
            if handle is not None and handle.screen() is not None:
                return handle.screen()
        except Exception:
            pass

        if app is not None:
            try:
                main_center = main_window.frameGeometry().center()
                for screen in app.screens():
                    if screen.availableGeometry().contains(main_center):
                        return screen
            except Exception:
                pass

    if app is not None:
        try:
            return app.primaryScreen()
        except Exception:
            pass
    return None


def _center_widget(widget, screen, activate=True):
    if widget is None:
        return False

    try:
        if widget.isMinimized():
            widget.showNormal()
    except Exception:
        pass

    try:
        if screen is None:
            widget.move(80, 80)
        else:
            geometry = screen.availableGeometry()
            margin = 32
            max_width = max(240, geometry.width() - (margin * 2))
            max_height = max(180, geometry.height() - (margin * 2))
            width = min(max(1, widget.width()), max_width)
            height = min(max(1, widget.height()), max_height)
            if widget.width() != width or widget.height() != height:
                widget.resize(width, height)

            x = geometry.x() + max(margin, int((geometry.width() - width) / 2))
            y = geometry.y() + max(margin, int((geometry.height() - height) / 2))
            widget.move(x, y)

        widget.show()
        widget.raise_()
        if activate:
            widget.activateWindow()
        return True
    except Exception:
        return False


def _skip_top_level_widget(widget, main_window, QtCore):
    if widget is None:
        return True
    try:
        if not widget.isVisible() or widget.isMinimized():
            return True
    except Exception:
        return True

    if _same_widget(widget, main_window):
        return True

    try:
        if not widget.windowTitle().strip():
            return True
    except Exception:
        return True

    try:
        transient_types = (
            QtCore.Qt.ToolTip,
            QtCore.Qt.Popup,
            QtCore.Qt.SplashScreen,
        )
        if widget.windowType() in transient_types:
            return True
    except Exception:
        pass

    return False


def _same_widget(left, right):
    if left is None or right is None:
        return False
    if left is right:
        return True
    try:
        return int(left.winId()) == int(right.winId())
    except Exception:
        return False


def _cmds_window_fallback(window_name):
    if not window_name:
        return False
    try:
        if cmds.window(window_name, exists=True):
            cmds.window(window_name, edit=True, topLeftCorner=(80, 80))
            return True
    except Exception:
        pass
    return False
