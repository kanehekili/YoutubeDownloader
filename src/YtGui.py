#!/usr/bin/env python3
'''
Created on Oct 25, 2019

@author: matze
'''
from YtModel import Downloader
import YtModel
import FFMPEGTools
from FFMPEGTools import Log, OSTools
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GLib, Pango, GdkPixbuf
import sys
import getopt
import threading

TARGET_ENTRY_TEXT = 0
DRAG_ACTION = Gdk.DragAction.COPY
TEXT_MAP = None
VERSION = "@xxxx@"
ICON_DIR = OSTools().joinPathes(OSTools().getLocalPath(__file__), "icons")
ICON_SIZE = Gtk.IconSize.LARGE_TOOLBAR  # or LARGE_TOOLBAR

def _t(s):
    if not s in TEXT_MAP:
        Log.warning('TEXT_MAP["%s"]="missing"', s)
        return s
    return TEXT_MAP[s]


class YtWindow(Gtk.Window):
    def __init__(self, model):
        '''
        Constructor
        '''
        self.should_abort = False
        self.model = model

        Gtk.Window.__init__(self, title=_t("TITLE"))
        self.config = model.config
        self._initWidgets()
        self.define_url_targets()
        self.currentProc = None
        
    def _initWidgets(self):
        self.set_icon_from_file(OSTools().joinPathes(ICON_DIR, "videoharvest.png"))
        self.set_default_size(self.model.getScreenX(), self.model.getScreenY())
        toolVbox = self._createToolbar()
        self.list = self._createList()
        self._syncUpdateButtons()
        buttonrow = self._createLowerButtonRow()
        mainbox = Gtk.VBox()
        self.add(mainbox)
     
        mainbox.pack_start(toolVbox, False, False, 0)
        mainbox.pack_start(self.list, True, True, 0)
        mainbox.pack_end(buttonrow, False, False, 0)
  
        self.set_border_width(5)
        self.connect("delete-event", self.on_winClose, None)
        self.connect("show", self.on_Startup, None)
        self.show_all()
        self.buttonInterrupt.hide()
 
    def _createToolbar(self):
        self.set_position(Gtk.WindowPosition.CENTER)

        toolbar = Gtk.Toolbar()
        newtb = Gtk.ToolButton(icon_name="list-add")  # Add manual URL
        newtb.set_tooltip_text(_t("TIP_TOOL_ADD"))
        newtb.connect("clicked", self.on_tool_add)
        opentb = Gtk.ToolButton(icon_name="document-open")  # Load a list
        opentb.set_tooltip_text(_t("TIP_TOOL_OPEN"))
        opentb.connect("clicked", self.on_tool_load)
        savetb = Gtk.ToolButton(icon_name="document-save")  # save a list
        savetb.set_tooltip_text(_t("TIP_TOOL_SAVE"))
        savetb.connect("clicked", self.on_tool_save)
        settings = Gtk.ToolButton(icon_name="document-properties")
        settings.set_tooltip_text(_t("TIP_TOOL_SETTINGS"))
        settings.connect("clicked", self.on_tool_settings)
        # always shown -user may decide which version to take: distro or git
        self.update = Gtk.ToolButton(icon_name="view-refresh")
        self.update.set_tooltip_text(_t("TIP_TOOL_UPDATE"))
        self.update.connect("clicked", self.on_tool_update)        
        if self.model.hasDistroYT():
            self.switcher = Gtk.ToggleToolButton()
            self.switcher.set_icon_widget(self._makeIcon("BackendDistro.png"))
            self.switcher.set_tooltip_text(_t('DISTRO_YT'))
            self.switcher.connect('toggled', self.onSwitchBackend)
        else:
            self.switcher = None
        grpLoad = Gtk.ToggleToolButton()
        grpLoad.set_icon_widget(self._makeIcon("SingleLoad.png"))
        grpLoad.set_tooltip_text(_t("TIP_GROUP_LOAD"))
        grpLoad.connect("clicked", self.onGroupLoad)
            
        dd = Gtk.ComboBoxText()
        dd.append_text(_t("COMBO_VIDEO"))
        dd.append_text(_t("COMBO_AUDIO"))
        dd.set_active(self.model.getDownloadTypeIndex())
        dd.set_tooltip_text(_t("TIP_TOOL_COMBO"))
        dd.connect("changed", self.on_tool_comboChanged)
        combo = Gtk.ToolItem()
        combo.add(dd)
        
        sep = Gtk.SeparatorToolItem()
        toolbar.insert(newtb, 0)
        toolbar.insert(opentb, 1)
        toolbar.insert(savetb, 2)
        toolbar.insert(settings, 3)
        toolbar.insert(self.update, 4)
        if self.switcher:
            toolbar.insert(self.switcher, 5)    
        toolbar.insert(sep, 6)
        toolbar.child_set(sep, expand=True);
        toolbar.insert(grpLoad, 7)
        toolbar.insert(combo, 8)

        vbox = Gtk.VBox(expand=False, spacing=2)
        vbox.pack_start(toolbar, False, False, 0)
        return vbox
    
    def _createList(self):
        # url,title,progress, downloadtype
        self.fileStore = Gtk.ListStore(str, str, float, str, str)
        theList = Gtk.TreeView(model=self.fileStore)
        theList.get_selection().set_mode(Gtk.SelectionMode.MULTIPLE)
        theList.set_grid_lines(Gtk.TreeViewGridLines.BOTH)
        for n, name in enumerate([_t("COL1"), _t("COL2"), _t("COL3"), _t("COL4")]):
            if n < 2:
                cell = Gtk.CellRendererText()
                column = Gtk.TreeViewColumn(name, cell, text=n);
                column.set_resizable(False)  # Since it does not work
                if n == 1: 
                    column.set_max_width(300)
                column.set_expand(True)
            elif n == 2:
                cell = Gtk.CellRendererProgress()
                column = Gtk.TreeViewColumn(name, cell, value=n);
                column.set_sizing(Gtk.TreeViewColumnSizing.FIXED)
                column.set_alignment(0.5)
            else:
                cell = Gtk.CellRendererText()
                cell.set_property('xalign', 0.5)
                cell.set_property('cell-background', 'lightblue')
                cell.set_property('foreground', 'darkgreen')
                column = Gtk.TreeViewColumn(name, cell, text=n);
                column.set_sizing(Gtk.TreeViewColumnSizing.FIXED)
                column.set_max_width(40)
                column.set_alignment(0.5)
            theList.append_column(column)
            
        # append an invisible column
        cell = Gtk.CellRendererText()
        column = Gtk.TreeViewColumn("fullurl", cell, text=4)
        column.set_visible(False)
        theList.append_column(column)
        
        theList.set_tooltip_text(_t("TIP_LIST"))
        self.selection = theList.get_selection()
        self.selection.connect("changed", self.on_selected)
        theList.connect("button_press_event", self.on_contextMenu) 
        theList.connect('key_press_event', self.on_List_key_press)
        theList.connect("row-activated", self.on_row_doubleClicked)
        swH = Gtk.ScrolledWindow()
        swH.add(theList)
        swH.connect("drag-data-received", self.on_drag_data_received)
        return swH
    
    def _makeIcon(self,filename):
        """Load and scale an icon for toolbar buttons."""
        ok, width, height = Gtk.IconSize.lookup(ICON_SIZE)
        if not ok:
            width, height = 16, 16  # fallback
        pixbuf = GdkPixbuf.Pixbuf.new_from_file(OSTools().joinPathes(ICON_DIR, filename))
        scaled = pixbuf.scale_simple(width, height, GdkPixbuf.InterpType.BILINEAR)
        img = Gtk.Image.new_from_pixbuf(scaled)
        img.show()
        return img
    

    def define_url_targets(self):
        self.list.drag_dest_set(Gtk.DestDefaults.ALL, [], DRAG_ACTION)
        self.list.drag_dest_set_target_list(None)
        self.list.drag_dest_add_text_targets()

    #unsetting the target is what makes the drag cursor refuse the drop, so the
    #user sees it before letting go instead of getting an error afterwards
    def _setDropEnabled(self, enabled):
        if enabled:
            self.define_url_targets()
        else:
            self.list.drag_dest_unset()
     
    def _createLowerButtonRow(self):
       
        frame = Gtk.Frame()
        frame.set_shadow_type(Gtk.ShadowType.ETCHED_IN)
        theBox = Gtk.HBox(expand=False, spacing=3)
        lowerBtnBox = Gtk.HBox(homogeneous=True, expand=False, spacing=3)
        
        self.spinner = Gtk.Spinner()
        theBox.pack_start(self.spinner, False, False, 5)
        
        self.statusField = Gtk.Label()
        self.statusField.set_ellipsize(Pango.EllipsizeMode.END)
        theBox.pack_start(self.statusField, expand=False, fill=False, padding=5)
        theBox.pack_end(lowerBtnBox, expand=False, fill=False, padding=5)
        self.buttonStart = Gtk.Button(label=_t("BUTTON_OK"), image=Gtk.Image(stock=Gtk.STOCK_APPLY))
        self.buttonStart.set_tooltip_text(_t("TIP_BTN_OK"))
        self.buttonStart.connect("clicked", self.on_download_clicked)
        lowerBtnBox.pack_end(self.buttonStart, True, True, 5)
        
        self.buttonInterrupt = Gtk.Button(label=_t("BTN_INTERRUPT"), image=Gtk.Image(icon_name="process-stop"))
        self.buttonInterrupt.connect("clicked", self.on_interrupt_clicked)
        lowerBtnBox.pack_end(self.buttonInterrupt, True, True, 5)
        
        self.buttonCanx = Gtk.Button(label=_t("BUTTON_CANX"), image=Gtk.Image(icon_name="system-shutdown"))
        self.buttonCanx.set_tooltip_text(_t("TIP_BTN_CANX"))
        self.buttonCanx.connect("clicked", self.on_close_clicked)
        lowerBtnBox.pack_end(self.buttonCanx, True, True, 5)
        frame.set_border_width(5)
        theBox.set_border_width(5)
        frame.add(theBox)
        return frame

    def _syncUpdateButtons(self):
        if not self.switcher:
            return         #No yt from distro installed:

        distroYtChosen = False if self.model.getYtBackend()==YtModel.BACKEND_LOCAL else True 
        if distroYtChosen:
            self.update.set_sensitive(False)
            self.switcher.set_active(False)
            YtModel.YOUTUBE_DL =YtModel.DISTRO_DL
        else:
            self.update.set_sensitive(True)
            self.switcher.set_active(True)
            YtModel.YOUTUBE_DL =YtModel.INTRINSIC_YT_PATH
        Log.info("yt-dlp backend: %s", YtModel.YOUTUBE_DL)

    def _cursorBusy(self):
        watch_cursor = Gdk.Cursor(Gdk.CursorType.WATCH)
        self.get_window().set_cursor(watch_cursor)
    
    def _cursorDefault(self):
        watch_cursor = Gdk.Cursor(Gdk.CursorType.ARROW)
        self.get_window().set_cursor(watch_cursor)
    
    
    def onSwitchBackend(self, widget):
        mode = widget.get_active()  # (GIT if pressed, Distro if not)
        if mode:
            widget.set_icon_widget(self._makeIcon("BackendGit.png")) #Git stuff -ignore distro if installed
            self.update.set_sensitive(True) 
            YtModel.YOUTUBE_DL =YtModel.INTRINSIC_YT_PATH
            self.model.setYtBackend(YtModel.BACKEND_LOCAL)
        else:
            widget.set_icon_widget(self._makeIcon("BackendDistro.png"))#revert to old distro stuff
            self.update.set_sensitive(False)
            YtModel.YOUTUBE_DL =YtModel.DISTRO_DL
            self.model.setYtBackend(YtModel.BACKEND_DISTRO)
        Log.info("Switched yt-dlp backend to: %s", YtModel.YOUTUBE_DL)


    def onGroupLoad(self,widget):
        mode = widget.get_active() #Playlist if pressed - default is not
        if mode:
            widget.set_icon_widget(self._makeIcon("MultiLoad.png"))
        else:
            widget.set_icon_widget(self._makeIcon("SingleLoad.png"))
        self.model.groupLoad=mode
            
            
    def showStatus(self, text):
        self.statusField.set_label(text) 
        self.statusField.set_tooltip_text(text)
        return GLib.SOURCE_REMOVE
    
    def clearStatus(self):
        self.statusField.set_label("")
        self.statusField.set_tooltip_text("")
        return GLib.SOURCE_REMOVE
    
    def on_winClose(self, widget, event, data):
        geo = self.get_allocation()
        self.model.setScreenX(geo.width)
        self.model.setScreenY(geo.height)
        self.config.store()

    def on_Startup(self, widget, data):
        GLib.idle_add(self.buttonInterrupt.hide)
        self.spinner.hide()
        if not self.model.hasValidLibrary(): 
            self._showError(_t("NO_DL"))

    def on_close_clicked(self, widget):
        self.should_abort = True
        self.on_winClose(None, None, None)
        Gtk.main_quit()

    def on_interrupt_clicked(self, widget):
        if self.currentProc is not None:
            self.currentProc.interrupt()

    def _longOperationStart(self):
        Log.debug("start long OP")
        self.should_abort = False
        self.buttonCanx.set_sensitive(False)
        # morph a button
        if self.currentProc is None:
            self.buttonStart.set_sensitive(False)
        else:
            #downloading: a dropped URL would start a second long operation
            #whose _longOperationDone clears currentProc and leaves the
            #downloader thread running unattended. A title fetch is short and
            #harmless, so dropping several URLs in a row stays possible.
            self._setDropEnabled(False)
            self.buttonStart.hide()
            self.buttonInterrupt.show()
        self.spinner.show()
        self.spinner.start()
        self._cursorBusy()
        self.clearStatus()
                
    def _longOperationDone(self):
        Log.debug("end long OP")
        self.spinner.stop()
        self.spinner.hide()
        self._cursorDefault()
        # morph a button
        if self.currentProc is not None:
            self.buttonInterrupt.hide()
            self.buttonStart.show()
            self.currentProc = None
            self._setDropEnabled(True)
        self.buttonStart.set_sensitive(True)
        self.buttonCanx.set_sensitive(True)

    def on_drag_data_received(self, widget, drag_context, x, y, data, info, time):
        #the target is unset while downloading, but a drag already in flight
        #when the download started still arrives here
        if self.currentProc is not None:
            self.showStatus(_t("STATUS_BUSY_DROP"))
            return
        if info == TARGET_ENTRY_TEXT:
            rawURL = data.get_data().decode("utf8").rstrip()
            parseResult = YtModel.convertURL(rawURL)
            if parseResult is not None:
                    # process spawned - returns immediately
                    self.addURL(parseResult.geturl())
                    return

        self._showError(_t("NOT_AN_URL_ERROR"))
    
    def addURL(self, path):
        if self._checkForDuplicates(path):
            return
        self._longOperationStart()
        self._fetchTitleList(path)

    def _fetchVideo(self, rows):
        if self.currentProc is None:
            self.currentProc = YTDownloader(self, rows)
            self._longOperationStart()
            w = WorkerThread(self.currentProc.processResult, self.currentProc)
            w.start()         

    def _fetchTitleList(self, url):
        proc = YTInfo(self, url)
        w = WorkerThread(proc.processResult, proc)
        w.start()
 
    def _checkForDuplicates(self, path):
        for rowData in self.fileStore:
            if rowData[4] == path and rowData[3] == self.model.getDownloadType():
                return True
        return False

    def injectRecordList(self, modelData):
        rowData = ["?", "?", 0.0, self.model.getDownloadType(), ""]
        for entry in modelData:
            newPath = entry[2]
            if not self._checkForDuplicates(newPath):
                nextIter = self.fileStore.append(rowData)
                self.fileStore.set_value(nextIter, 0, entry[0])  # short url
                self.fileStore.set_value(nextIter, 1, entry[1])  # title
                self.fileStore.set_value(nextIter, 4, entry[2])  # long url
        return GLib.SOURCE_REMOVE
    
    def updateTitle(self, aiter, text):
        self.fileStore.set_value(aiter, 1, text.split('.')[0]) #remove tech .fxxx data
        return GLib.SOURCE_REMOVE    
    
    def injectStatus(self, aniter, aFloat):
        self.fileStore.set_value(aniter, 2, aFloat)
        return GLib.SOURCE_REMOVE
   
    def on_selected(self, selection):
        (model, paths) = selection.get_selected_rows()
        hasItems = len(self.fileStore) != 0
        txt = []
        if len(paths) > 0:
            for item in paths:
                txt.append(model[item][1])
            res = "/".join(txt)
            self.showStatus(res)                                        

        else:
            self.clearStatus()

    def on_contextMenu(self, treeView, event):
        if event.button != 3:
            return False
        menu = Gtk.Menu()
        menu.attach_to_widget(treeView)
        path = treeView.get_path_at_pos(int(event.x), int(event.y))
        if path is not None:
            self.selection.select_path(path[0])
            rm = Gtk.MenuItem()
            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            box.pack_start(Gtk.Image(icon_name="list-remove"), False, False, 0)
            box.pack_start(Gtk.Label(label=_t("MENU_DEL")), False, False, 0)
            rm.add(box)
            rm.connect("activate", self.on_delete_clicked)
            menu.add(rm)

            mopen = Gtk.MenuItem()
            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            box.pack_start(Gtk.Image(icon_name="document-open"), False, False, 0)
            box.pack_start(Gtk.Label(label=_t("MENU_OPEN")), False, False, 0)
            mopen.add(box)
            mopen.connect("activate", self.on_open_clicked)
            menu.add(mopen)
            reload = Gtk.MenuItem()
            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            box.pack_start(Gtk.Image(icon_name="go-down"), False, False, 0)
            box.pack_start(Gtk.Label(label=_t("MENU_RELOAD")), False, False, 0)
            reload.add(box)
            reload.connect("activate", self.on_reload_clicked)
            menu.add(reload)
        
        rmall = Gtk.MenuItem()
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        box.pack_start(Gtk.Image(icon_name="edit-delete"), False, False, 0)
        box.pack_start(Gtk.Label(label=_t("MENU_DEL_ALL")), False, False, 0)
        rmall.add(box)
        rmall.connect("activate", self.on_deleteAll_clicked)
        menu.add(rmall)
        menu.show_all()
        menu.set_accel_group(None)
        menu.popup(None, None, None, None, event.button, event.time)

        return True  
    
    def on_row_doubleClicked(self, widget, row, col):
        model = widget.get_model()
        fn = model[row][1]
        dnwType = model[row][3]
        if dnwType == YtModel.MODE_VIDEO:
            target = self.model.getVideoPath()
        else:
            target = self.model.getMusicPath()
        
        Log.debug("Looking for '%s' in %s", fn, target)
        found = OSTools().findFiles(target, fn)
        if found:
            Log.info("Playing %s", found[0])
            YtModel.play(found[0])
        else:
            Log.info("No file matching '%s' below %s", fn, target)
        return True

    def on_List_key_press(self, treeview, event):
        # code:119 val:65535 = delete
        val = event.get_keyval()[1]
        scan = event.get_scancode()
        if scan == 119 and val == 65535:
            (model, paths) = self.selection.get_selected_rows()
            if paths is not None:
                for item in reversed(paths):
                    aiter = model.get_iter(item)
                    model.remove(aiter)
                return True
        return False

    def on_delete_clicked(self, widget):
        (model, paths) = self.selection.get_selected_rows()
        if len(paths) > 0:
            for item in reversed(paths):
                aiter = model.get_iter(item)
                model.remove(aiter)
            
    def on_open_clicked(self, widget):
        (model, paths) = self.selection.get_selected_rows()
        item = paths[0]
        dnwType = model[item][3]
        if dnwType == YtModel.MODE_VIDEO:
            target = self.model.getVideoPath()
        else:
            target = self.model.getMusicPath()
        YtModel.openFolder(target)
    
    # force download - remove file for yt...
    def on_reload_clicked(self, widget):
        (model, paths) = self.selection.get_selected_rows()
        if paths is not None:
            rows = []
            for item in paths:
                aiter = model.get_iter(item)
                fn = model[aiter][1]
                dnwType = model[aiter][3]
                if dnwType == YtModel.MODE_VIDEO:
                    target = self.model.getVideoPath()
                else:
                    target = self.model.getMusicPath()
                #every match goes, not just the first one per folder: a merged
                #download leaves .fNNN fragments behind that yt-dlp would reuse
                for path in OSTools().findFiles(target, fn):
                    Log.info("Force reload - removing %s", path)
                    YtModel.removeFile(path)
                rows.append(item)
            self._fetchVideo(rows)
    
    def on_download_clicked(self, widget):
        if len(self.fileStore) > 0:
            self._fetchVideo(None)
    
    def on_deleteAll_clicked(self, widget):
        self.fileStore.clear()
    
    '''
    def updateDownloadButton(self):
        model_paths = self.selection.get_selected_rows()
        hasSelection = len(model_paths[1])>0
        self.buttonStart.set_sensitive( hasSelection)
    '''
        
    def _showError(self, text):
        image = Gtk.Image()
        image.set_from_icon_name("dialog-warning", Gtk.IconSize.DIALOG)
        image.show()
        
        dialog = Gtk.MessageDialog(parent=self, flags=0, title=_t("DIALOG_ERROR_TITLE"), message_type=Gtk.MessageType.ERROR,
            buttons=Gtk.ButtonsType.OK, text=_t("DIALOG_ERROR_HEADER"), image=image)
        dialog.format_secondary_text(text)
        dialog.run()
        dialog.destroy()   
        return False   

    def _showMessage(self, text):
        image = Gtk.Image()
        image.set_from_icon_name("dialog-information", Gtk.IconSize.DIALOG)
        image.show()
        
        dialog = Gtk.MessageDialog(parent=self, flags=0, title=_t("DIALOG_INFO_TITLE"), message_type=Gtk.MessageType.INFO,
            buttons=Gtk.ButtonsType.OK, text=None, image=image)
        dialog.format_secondary_text(text)
        dialog.run()
        dialog.destroy()   
        return False  

    def on_tool_add(self, widget):
        dialog = URLDialog(self)
        response = dialog.run()
        error = False
        if response == Gtk.ResponseType.OK:
            rawURL = dialog.getInput()
            error = True
            parseResult = YtModel.convertURL(rawURL)
            if parseResult is not None: 
                self.addURL(parseResult.geturl())
                error = False
        dialog.destroy() 
        if error:
            self._showError(_t("NOT_AN_URL_ERROR"))
        
    def on_tool_load(self, widget):
        urls = self.model.getURLList()
        for item in urls:
            if len(item) == 4:
                fullUrl = ""
            else:
                fullUrl = item[4]
            rowData = [item[0], item[1], float(item[2]), item[3], fullUrl]
            self.fileStore.append(rowData)
        self.showStatus(_t("LIST_LOADED"))

    def on_tool_save(self, widget):
        item = self.fileStore.get_iter_first ()
        urls = []
        while (item != None):
            viewid = self.fileStore.get_value (item, 0)
            title = self.fileStore.get_value (item, 1)
            mode = self.fileStore.get_value (item, 2)
            recType = self.fileStore.get_value (item, 3)
            url = self.fileStore.get_value (item, 4)
            urls.append([viewid, title, str(mode), str(recType), url])
            item = self.fileStore.iter_next(item)
        self.model.setURLList(urls)
        self.showStatus(_t("LIST_SAVED"))

    def on_tool_comboChanged(self, widget):
        # 0==Video, 1== Audio
        self.model.setDownloadTypeIndex(widget.get_active())
        
        # update the list - is more intuitive
        nextIter = self.fileStore.get_iter_first ()
        while (nextIter != None):
            self.fileStore.set_value(nextIter, 3, self.model.getDownloadType())
            nextIter = self.fileStore.iter_next(nextIter)
        
    def on_tool_settings(self, widget):
        dialog = SettingsDialog(self)
        response = dialog.run()
        if response == Gtk.ResponseType.OK:
            v = dialog.getVideoPath()
            a = dialog.getAudioPath()
            f = dialog.getFormat()
            af = dialog.getAudioFormat()
            b = dialog.getBrowser()
            self.model.setVideoPath(v)
            self.model.setMusicPath(a)
            self.model.setFormat(f)
            self.model.setAudioFormat(af)
            self.model.setBrowser(b)
        dialog.destroy() 


    '''
    pkexec + the download take seconds. Called straight from the handler it
    blocks the main loop, so neither the wait cursor nor the spinner is ever
    painted - the window just freezes. Off the main thread like every other
    long operation, both show up.
    '''

    def on_tool_update(self, widget):
        self.update.set_sensitive(False)
        self._longOperationStart()
        self.showStatus(_t("STATUS_UPDATING"))
        proc = YTUpdater(self)
        w = WorkerThread(proc.processResult, proc)
        w.start()


class SettingsDialog(Gtk.Dialog):

    def __init__(self, parent):
        Gtk.Dialog.__init__(self, title=_t("SETTINGS_DLG"), parent=parent, flags=0)
        self.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
             Gtk.STOCK_OK, Gtk.ResponseType.OK)
        self.parent = parent
        self.set_default_response(Gtk.ResponseType.OK)
        x = parent.model.getScreenX() / 2
        y = parent.model.getScreenY() / 6
        self.set_default_size(x, y)
        self._initWidgets()
        
    def _initWidgets(self):
        # text = _t("SETTINGS_LABEL")
        # grpLabel= Gtk.Label()
        # grpLabel.set_markup("<b>%s</b>"%text)
        # grpLabel.set_justify(Gtk.Justification.FILL)
        headBox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        # headBox.pack_start(grpLabel, True, True,5)
        gtkdummyBox = Gtk.VBox()
        videoBox = Gtk.HBox()
        audioBox = Gtk.HBox()
        vlbl = Gtk.Label(label=_t("SET_VIDEO_LBL"))
        vlbl.set_halign(Gtk.Align.START);
        vlbl.set_margin_start(5)  # Gtk has NO documentation about this (margin_left==deprecated)"
        gtkdummyBox.pack_start(vlbl, False, False, 0)
        gtkdummyBox.pack_start(videoBox, True, True, 5)
        albl = Gtk.Label(label=_t("SET_AUDIO_LBL"))
        albl.set_halign(Gtk.Align.START)
        albl.set_margin_start(5) 
        gtkdummyBox.pack_start(albl, False, False, 0)
        gtkdummyBox.pack_start(audioBox, True, True, 5)

        self.ventry = Gtk.Entry()
        self.ventry.set_text(self.parent.model.getVideoPath())
        fc = Gtk.Button(image=Gtk.Image(icon_name="folder"))
        fc.connect("clicked", self._onVideoChanged)
        videoBox.pack_start(self.ventry, True, True, 5)
        videoBox.pack_end(fc, False, False, 5)
        
        self.aentry = Gtk.Entry()
        self.aentry.set_text(self.parent.model.getMusicPath())
        fc = Gtk.Button(image=Gtk.Image(icon_name="folder"))
        fc.connect("clicked", self._onAudioChanged)
        audioBox.pack_start(self.aentry, True, True, 5)
        audioBox.pack_end(fc, False, False, 5)

        loadBox = Gtk.VBox()
        loadSettings = Gtk.Frame()
        loadSettings.set_label(_t("DL_SETTINGS_TITLE"))
        loadSettings.add(loadBox)
        
        rbmp4 = Gtk.RadioButton.new_with_label_from_widget(None, _t("SEL_MP4")) 
        rbmp4.connect("toggled", self._on_button_toggled, "0")
        rbmkv = Gtk.RadioButton.new_with_label_from_widget(rbmp4, _t("SEL_MKV"))
        rbmkv.connect("toggled", self._on_button_toggled, "1")
        rbany = Gtk.RadioButton.new_with_label_from_widget(rbmp4, _t("SEL_ANY"))
        rbany.connect("toggled", self._on_button_toggled, "2")

        # audio format - only used for "Audio only" downloads
        audioFmtBox = Gtk.VBox()
        audioFmtSettings = Gtk.Frame()
        audioFmtSettings.set_margin_top(10)
        audioFmtSettings.set_label(_t("DL_AUDIO_TITLE"))
        audioFmtSettings.add(audioFmtBox)

        rbmp3 = Gtk.RadioButton.new_with_label_from_widget(None, _t("SEL_MP3"))
        rbmp3.connect("toggled", self._on_audio_button_toggled, "0")
        rbopus = Gtk.RadioButton.new_with_label_from_widget(rbmp3, _t("SEL_OPUS"))
        rbopus.connect("toggled", self._on_audio_button_toggled, "1")
        rborig = Gtk.RadioButton.new_with_label_from_widget(rbmp3, _t("SEL_ORIGINAL"))
        rborig.connect("toggled", self._on_audio_button_toggled, "2")

        self.audioFormat = self.parent.model.getAudioFormat()
        aindx = self.parent.model.AUDIO_FORMATS.index(self.audioFormat)
        if aindx == 1:
            rbopus.set_active(True)
        elif aindx == 2:
            rborig.set_active(True)
        else:
            rbmp3.set_active(True)
        audioFmtBox.pack_start(rbmp3, False, False, 3)
        audioFmtBox.pack_start(rbopus, False, False, 3)
        audioFmtBox.pack_start(rborig, False, False, 3)

        #add browser choice
        brauseBox = Gtk.VBox()
        brauseBox.set_border_width(5)
        brauseSettings = Gtk.Frame()
        brauseSettings.set_margin_top(10)
        brauseSettings.set_label(_t("DL_BROWSER_TITLE"))
        brauseSettings.add(brauseBox)        
        
        
        self.browserChoice = Gtk.ComboBoxText()
        self.browserChoice.append("firefox","firefox")
        self.browserChoice.append("chromium","chromium")
        self.browserChoice.append("chrome","chrome")
        self.browserChoice.append("brave","brave")
        brauseBox.pack_start(self.browserChoice, False, False, 0)
        
        #usw
        self.browserChoice.set_active_id(self.parent.model.getBrowser())
        self.browserChoice.set_tooltip_text(_t("DL_BROWER_TIP"))
        #self.browserChoice.connect("changed", self._onBrauserChanged)
        
        
        self.format = self.parent.model.getFormat()
        indx = self.parent.model.FORMATS.index(self.format)
        if indx == 0:
            rbmp4.set_active(True)
        elif indx == 1:
            rbmkv.set_active(True)
        else:
            rbany.set_active(True)
        loadBox.pack_start(rbmp4, False, False, 3)
        loadBox.pack_start(rbmkv, False, False, 3)
        loadBox.pack_start(rbany, False, False, 3)
        
        # Version & credentials
        versBox = Gtk.HBox()
        versBox.set_border_width(5)
        lbl = Gtk.Label()
        lbl.set_markup('<span size="small">V:' + VERSION + '</span>')
        
        versBox.pack_start(lbl, False, False, 2)
        
        lbl = Gtk.Label()
        lbl.set_markup('<span size="small">Copyright (c) 2019-26 Kanehekili</span>')
        versBox.pack_start(lbl, False, False, 2)
        
        box = self.get_content_area()
        box.set_border_width(15)
        box.add(headBox)
        box.add(gtkdummyBox)
        box.add(loadSettings)
        box.add(audioFmtSettings)
        box.add(brauseSettings)
        box.add(versBox)

        self.show_all()
        
    def  _onVideoChanged(self, widget):
        dialog = Gtk.FileChooserDialog(title=_t("FOLDER_VIDEO_SAVE"), parent=self, action=Gtk.FileChooserAction.SELECT_FOLDER)
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        dialog.set_filename(self.parent.model.getVideoPath())
        response = dialog.run()
        thePath = None
        if response == Gtk.ResponseType.OK:
            thePath = dialog.get_filename()
            self.ventry.set_text(thePath)
        dialog.destroy()

    def  _onAudioChanged(self, widget):
        dialog = Gtk.FileChooserDialog(title=_t("FOLDER_AUDIO_SAVE"), parent=self, action=Gtk.FileChooserAction.SELECT_FOLDER)
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        dialog.set_filename(self.parent.model.getMusicPath())
        response = dialog.run()
        thePath = None
        if response == Gtk.ResponseType.OK:
            thePath = dialog.get_filename()
            self.aentry.set_text(thePath)
        dialog.destroy() 
    '''
    def _onBrauserChanged(self,widget):
        text = widget.get_active_text()
        #save it to some model
        print("Test brauser:",text)
    '''        
        
    def _on_button_toggled(self, widget, idx):
        if widget.get_active():
            indx = int(idx)
            self.format = self.parent.model.FORMATS[indx]

    def _on_audio_button_toggled(self, widget, idx):
        if widget.get_active():
            indx = int(idx)
            self.audioFormat = self.parent.model.AUDIO_FORMATS[indx]

    def getVideoPath(self):
        return self.ventry.get_text()
    
    def getAudioPath(self):
        return self.aentry.get_text()

    def getFormat(self):
        return self.format

    def getAudioFormat(self):
        return self.audioFormat

    def getBrowser(self):
        return self.browserChoice.get_active_text()

class URLDialog(Gtk.Dialog):

    def __init__(self, parent):
        Gtk.Dialog.__init__(self, _t("URL_DLG"), parent, 0)
        self.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
             Gtk.STOCK_OK, Gtk.ResponseType.OK)
        geo = parent.get_allocation()
        x = geo.width * 2 / 3
        y = parent.model.getScreenY() / 8
        self.set_default_size(x, y)
        self._initWidgets()
               
    def _initWidgets(self):
        text = _t("ENTER_URL")
        grpLabel = Gtk.Label()
        grpLabel.set_markup("<b>%s</b>" % text)
        grpLabel.set_justify(Gtk.Justification.FILL)
        headBox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        headBox.pack_start(grpLabel, True, True, 5)
        
        self.entry = Gtk.Entry()
        headBox.pack_start(self.entry, True, True, 0)
        self.entry.set_margin_start(5)
        self.entry.set_margin_end(5)
        
        box = self.get_content_area()
        box.add(headBox)
        self.show_all()
        
    def getInput(self):
        return self.entry.get_text()            

        
class WorkerThread(threading.Thread):

    def __init__(self, callback, processor):
        threading.Thread.__init__(self)
        self.callback = callback
        self.processor = processor

    def run(self):
        res = self.processor.run()
        # The callback runs a GUI task, so wrap it!
        GLib.idle_add(self.callback, res)
        
    def interrupt(self):
        self.processor.interrupt()


# TODO model: we should not work on list stores!
class YTDownloader():

    def __init__(self, ytWin, treeRows):
        self.parent = ytWin
        self.current = None
        self.proc = None
        self.treeRows = treeRows

    def interrupt(self):
        if self.proc is not None:
            self.proc.stop()

    def isInterrupted(self):
        return self.proc is not None and self.proc.isInterrupted()

    def run(self):
        fs = self.parent.fileStore
        if self.treeRows is None:
            aiter = fs.get_iter_first ()
            currIndex = -1
        else:
            aiter = fs.get_iter(self.treeRows[0])
            currIndex = 0
        
        quality = self.parent.model.getFormat()
        audioFormat = self.parent.model.getAudioFormat()
        browser = self.parent.model.getBrowser()

        self.proc = Downloader(self)
        while (aiter != None and not self.isInterrupted()):
            self.current = aiter
            mode, targetDir = self._downloadType(fs, aiter)
            if currIndex >= 0 or fs.get_value(aiter, 2) < 99.99:
                
                self.onProgress(0.0, "0.0KiB")
                url = fs.get_value (aiter, 4)
                res = self.proc.download(url, mode, quality,browser, targetDir, audioFormat)
                if res.hasError():
                    return res.error
            if currIndex == -1:
                aiter = fs.iter_next(aiter)
            else:
                currIndex += 1
                if len(self.treeRows) > currIndex:
                    aiter = fs.get_iter(self.treeRows[currIndex])
                else:
                    aiter = None
        return None
    
    def _downloadType(self, fs, aiter):
        mode = fs.get_value(aiter, 3)
        if mode == YtModel.MODE_AUDIO:
            targetDir = self.parent.model.getMusicPath()
        else:
            targetDir = self.parent.model.getVideoPath()
        return (mode, targetDir) 
                
    def onProgress(self, progress, speed):
        if self.current is not None:
            self._broadcastData(progress, speed) 

    def onProgressDone(self, fulltext, filename):
        if self.current is not None:
            self._broadcastData(100.0, fulltext)
            self._updateTitle(filename)  # that might differ from peek

    def _broadcastData(self, progress, info):
        if progress is not None:
            GLib.idle_add(self.parent.injectStatus, self.current, progress)
        if info is not None: 
            GLib.idle_add(self.parent.showStatus, info)
        self.__clearEvents()

    def _updateTitle(self, title):
        if title is not None: 
            GLib.idle_add(self.parent.updateTitle, self.current, title)
            self.__clearEvents()
                          
    def processResult(self, res):
        self.parent._longOperationDone()
        if res is not None:
            self.parent._showError(res)
        elif self.isInterrupted():
            self.parent.showStatus(_t("STATUS_INTERRUPT"))
        else:
            self.parent.showStatus(_t("STATUS_ALL_DONE"))
        return GLib.SOURCE_REMOVE
    
    def __clearEvents(self):
        while Gtk.events_pending():
            Gtk.main_iteration()


class YTInfo():

    def __init__(self, ytWin, url):
        self.target = url
        self.parent = ytWin
         
    def run(self):
        # push into #processResults
        return YtModel.getListInfo(self.target,self.parent.model.groupLoad)
     
    def processResult(self, res):
        if res.hasError() and res.result is None:
            self._handleError(res.error)
        else:
            # result from YtModel
            #splitUrl = self.target.split("playlist")  # url and list/id
            splitUrl = self.target.split("list")  # url and list/id
            isList = len(splitUrl) > 1
            lines = res.result
            titles = []
            for entry in lines:
                data = []
                data.append(entry["id"])
                data.append(entry["title"])
                if isList:  # makes it only possible for youtube lists...
                    if "url" in entry:
                        fullUrl = entry["url"]
                    elif "webpage_url" in entry:
                        fullUrl = entry["webpage_url"]
                    self.target=fullUrl
                        
                data.append(self.target)

                titles.append(data)
            self.parent.injectRecordList(titles)
            if res.hasError():
                self.parent.showStatus(res.error)
            self.parent._longOperationDone()
        return GLib.SOURCE_REMOVE
     
    def _handleError(self, result):
        self.parent._longOperationDone()
        self.parent._showError(result)

    def interrupt(self):
        pass


class YTUpdater():
    """pkexec yt-dlp -U, off the main thread so the wait cursor is painted"""

    def __init__(self, ytWin):
        self.parent = ytWin

    def run(self):
        # push into #processResult
        return YtModel.updateYt()

    def processResult(self, res):
        #before the dialogs - the old code returned on error and left the
        #spinner running and the buttons dead for the rest of the session
        self.parent._longOperationDone()
        self.parent.update.set_sensitive(
            self.parent.model.getYtBackend() == YtModel.BACKEND_LOCAL)
        if res.hasError():
            self.parent._showError(res.error)
        elif res.result:
            self.parent._showMessage('\n'.join(res.result))
        return GLib.SOURCE_REMOVE

    def interrupt(self):
        pass


def parseOptions(args):
    res = {}
    res["logConsole"] = False
    try:
        opts, args = getopt.getopt(args[1:], "cd", ["console", "debug"])
    except getopt.GetoptError as err:
        print(err)
        sys.exit(2)

    for o, a in opts:
        if o in ("-d", "--debug"):
            FFMPEGTools.setLogLevel("Debug")
        elif o in ("-c", "--console"):
            res["logConsole"] = True
        else:
            print("Undef:", o)
    return res


def start():
    # Set WM_CLASS for the window
    GLib.set_prgname("VideoDownloader")
    res = parseOptions(sys.argv)
    FFMPEGTools.setupRotatingLogger("YtDownloader", res["logConsole"])
    Log.info("YtDownloader %s", VERSION)
    Log.info("yt-dlp backend: %s", YtModel.YOUTUBE_DL)
    model = YtModel.Model()
    global TEXT_MAP
    TEXT_MAP = model.text
    win = YtWindow(model)
    win.set_role("VideoDownloader")
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()

 
if __name__ == '__main__':
    start()
    pass 
