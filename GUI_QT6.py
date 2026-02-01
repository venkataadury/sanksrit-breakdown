#!/usr/bin/env python3
import numpy as np
import os,sys
from memory_data import *
import sys
import shutil
from PyQt6.QtCore import Qt
from PyQt6.QtCore import QObject, QEvent
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QLineEdit, QTextEdit, QPushButton,
                             QMenuBar,QFileDialog)
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QCompleter

os.environ["QT_IM_MODULE"] = "ibus"
os.environ["XMODIFIERS"] = "@im=ibus"


LETTERS=list("abcdefghijklmnopqrstuvwxyz")
FILES=["data/"+str(f) for f in os.listdir("data/") if f.endswith(".md")]
FORCED_WORDS=[]
CURRENT_FORCED_WORDS=[]

class MyEventFilter(QObject):
    def __init__(self,o):
        super().__init__(o)
        self.origin=o
        print("Initialized")
    def eventFilter(self, obj, event):
        # Check if the event is a key press in our main editor
        #if obj == self.main_editor and event.type() == event.Type.KeyPress:
        #print(event.type())
        if event.type() == event.Type.KeyPress or event.type()==event.Type.InputMethod or (event.type()==51):
            #print("Key pressed on:",obj)

            if ((event.type() == event.Type.KeyPress) and (event.key() == Qt.Key.Key_Tab)) or ((event.type()==51) and (event.nativeVirtualKey()==65289)): # 65289 = 'Tab'
                print("Event type:",event.type())
                #print(dir(event))
                # If the autocomplete popup is open, 'activate' the current selection
                if self.origin.current_completer.popup().isVisible():
                    self.origin.current_completer.popup().setCurrentIndex(self.origin.current_completer.popup().model().index(0,0))
                    index = self.origin.current_completer.popup().currentIndex()
                    # Get the text of the selected suggestion
                    completion = str(self.origin.current_completer.completionModel().data(index))
                    addn=("|".join(self.origin.base_kb[completion]))
                    if len(addn): completion = completion+"|"+addn
                    print(completion,"as completion")
                    self.origin._completer_insert_completion(completion)
                    self.origin.current_completer.popup().hide()
                    return True # Event handled, don't insert a literal Tab

        return super().eventFilter(obj, event)
class HindiEditor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Hindi Active Editor")
        self.resize(800, 600)

        # --- 1. Menu Bar ---
        self._create_menu_bar()

        # --- 2. Main Layout Setup ---
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # --- 3. The Large Multi-line Box (Now First) ---
        # Height is 150px, but it expands to fill available space
        self.entry_large = QTextEdit()
        self.entry_large.setPlaceholderText("पद्यम्")
        self.entry_large.setStyleSheet("font-size: 24px;")

        btn_large = QPushButton("Save poem")
        btn_large.clicked.connect(lambda: self._handle_submit("Large Box", self.entry_large.toPlainText()))

        layout.addWidget(self.entry_large)
        layout.addWidget(btn_large)

        # --- 4. The Single Line Box (Now Second) ---
        mid_row = QHBoxLayout()
        self.entry_small = QLineEdit()
        self.entry_small.setPlaceholderText("Word...")
        self.entry_small.setStyleSheet("font-size: 21px;")

        btn_small = QPushButton("पदच्छेदनम् (add word)")
        btn_small.clicked.connect(lambda: self._handle_submit("Small Box", self.entry_small.text()))

        mid_row.addWidget(self.entry_small)
        mid_row.addWidget(btn_small)
        layout.addLayout(mid_row)

        self.frozen_entry = QTextEdit()
        self.frozen_entry.setFixedHeight(80)
        self.frozen_entry.setPlaceholderText("[Added Words - Don't edit unless a mistake is made]")
        #self.frozen_entry.setReadOnly(True)
        self.frozen_entry.setStyleSheet("font-size: 24px;")
        layout.addWidget(self.frozen_entry)

        # --- 5. The Main Editor (Bottom) ---
        self.main_editor = QTextEdit()
        self.main_editor.setStyleSheet("font-size: 24px;")
        self.main_editor.setPlaceholderText("पदपरिचयः - Start typing")
        layout.addWidget(self.main_editor)

        # Status Bar for feedback
        self.statusBar().showMessage("Ready")
        self.tempfolder=".TEMP"+("".join(list(np.random.choice(LETTERS,16,replace=True))))
        print("[INFO]: Using temp folder:",self.tempfolder)
        os.mkdir(self.tempfolder)

        # Setup dictionaries
        self.base_kb=KnowledgeBase()
        for f in FILES: self.base_kb.loadFile(f)

        self.word_kb=KnowledgeBase()
        for f in FILES: self.base_kb.loadFile(f)
        print("[INFO]:",len(self.base_kb),"words read")

        self.live_poem=KnowledgeBase()
        for w in FORCED_WORDS: self.live_poem.words.addWord(w,[""])

        # QCompleter?
        self.completer = QCompleter(list(self.base_kb.words.data.keys()))
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer.setMaxVisibleItems(3)
        self.completer.setWidget(self.main_editor) # 'main_editor' is your 3rd box

        self.backup_completer = QCompleter(list(self.live_poem.words.data.keys()))
        self.backup_completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.backup_completer.setMaxVisibleItems(3)
        self.backup_completer.setWidget(self.main_editor) # 'main_editor' is your 3rd box
        self.completer.popup().setStyleSheet("color: grey; font-size: 19px;")
        self.backup_completer.popup().setStyleSheet("color: red; font-size: 18px;")


        self.main_editor.textChanged.connect(self._handle_autocomplete)
        self.completer.activated.connect(self._completer_insert_completion)
        self.backup_completer.activated.connect(self._completer_insert_completion)

        self.filter = MyEventFilter(self)
        self.main_editor.installEventFilter(self.filter)
        self.completer.installEventFilter(self.filter)
        self.backup_completer.installEventFilter(self.filter)
        self.installEventFilter(self.filter)

        self.current_completer=self.completer


    def closeEvent(self, event):
        shutil.rmtree(self.tempfolder)

    def _create_menu_bar(self):
        menu_bar = self.menuBar()

        # File Menu
        file_menu = menu_bar.addMenu("&File")

        new_action = QAction("New", self)
        save_action = QAction("Save", self)
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        #save_action.triggered.connect(lambda : print(self.toMarkdown()))
        save_action.triggered.connect(self.save)

        file_menu.addAction(new_action)
        file_menu.addAction(save_action)
        file_menu.addSeparator()
        file_menu.addAction(exit_action)

        # Edit Menu
        edit_menu = menu_bar.addMenu("&Edit")
        edit_menu.addAction("Undo")
        edit_menu.addAction("Redo")

    def _handle_submit(self, source, content):
        global FORCED_WORDS,CURRENT_FORCED_WORDS
        # Displays the submitted text in the status bar (Hindi supported)
        if source=="Large Box":
            self.statusBar().showMessage(f"Submitted poem: {content[:20]}...")
            content_raw=content.split()
            for w in content_raw:
                if w not in FORCED_WORDS: FORCED_WORDS.append(w)
                self.backup_completer.model().setStringList(FORCED_WORDS)
            poem_out=open(os.path.join(self.tempfolder,"poem.txt"),"w")
            poem_out.write(content)
            poem_out.write("\n")
            poem_out.close()
        elif source=="Small Box":
            self.statusBar().showMessage(f"Received word: {content[:20]}")
            content_raw=content.strip()
            if content_raw not in CURRENT_FORCED_WORDS:
                if content_raw not in FORCED_WORDS: FORCED_WORDS.append(content_raw)
                CURRENT_FORCED_WORDS.append(content_raw)
                self.frozen_entry.setText(self.frozen_entry.toPlainText()+content_raw+" ")
                self.backup_completer.model().setStringList(FORCED_WORDS)
                self._autocomplete_automatic(content_raw)
                self.entry_small.setText("")
            else: self.statusBar().showMessage(f"Word exists: {content[:20]}...")

    def _handle_autocomplete(self):
        # Get the word currently being typed
        cursor = self.main_editor.textCursor()
        cursor.select(cursor.SelectionType.WordUnderCursor)
        completion_prefix = cursor.selectedText()

        # Only show suggestions if we have at least 1 character
        if len(completion_prefix) < 1:
            self.completer.popup().hide()
            return
        self.current_completer=self.completer

        # Filter the list based on what was typed
        if completion_prefix != self.completer.completionPrefix():
            self.completer.setCompletionPrefix(completion_prefix)

            # Position the popup correctly at the cursor location
            cr = self.main_editor.cursorRect()
            cr.setWidth(self.completer.popup().sizeHintForColumn(0)
                        + self.completer.popup().verticalScrollBar().sizeHint().width())
            self.completer.complete(cr)
            if self.completer.completionCount(): return

            self.current_completer=self.backup_completer
            self.backup_completer.setCompletionPrefix(completion_prefix)
            cr = self.main_editor.cursorRect()
            cr.setWidth(self.backup_completer.popup().sizeHintForColumn(0)
                        + self.backup_completer.popup().verticalScrollBar().sizeHint().width())
            self.backup_completer.complete(cr)

    def _completer_insert_completion(self, completion):
        if completion:
            cursor = self.main_editor.textCursor()
            # Select the prefix we typed (the word under cursor)
            cursor.select(cursor.SelectionType.WordUnderCursor)
            # Replace the prefix with the full suggestion
            cursor.insertText(completion)
            self.main_editor.setTextCursor(cursor)
            self.current_completer.popup().hide()

    def toMarkdown(self):
        self._handle_submit("Large Box", self.entry_large.toPlainText()) # Save the poem by force
        ret="## श्लोक: - XX\n\n"
        try: ret+="".join(open(os.path.join(self.tempfolder,"poem.txt"),"r").readlines())
        except FileNotFoundError: print("FnF")
        ret+="\n## पदच्छेद:\n\n"
        ret+=self.frozen_entry.toPlainText().replace(" ",",")+"\n"
        ret+="\n## पदपरिचय:\n\nपदम्|प्रातिपदिकम्/धतु:|पदपरिचय:|\n----|-----------|------\n"
        ret+=self.main_editor.toPlainText()
        ret+="\n\n## अन्वयक्रम:\n"
        return ret

    def save(self):
        savetxt=self.toMarkdown()
        print("[INFO]: Output start")
        print(savetxt)
        print("[INFO]: Output end")
        file_path, _ = QFileDialog.getSaveFileName(self, "Save File", "", "Padyam (MD) Files (*.md);;All Files (*)")
        if not len(file_path): return
        outf=open(file_path,"w")
        outf.write(savetxt+"\n")
        outf.close()

    def _autocomplete_automatic(self,w):
        ac=self.base_kb[w]
        if ac=="": return
        rawtxt=self.main_editor.toPlainText()
        self.main_editor.setText(rawtxt+"\n"+w+"|"+("|".join(ac)))



if __name__ == "__main__":
    app = QApplication(sys.argv)
    # Applying a modern font to the whole app for best Hindi support
    app.setStyleSheet("QWidget { font-family: 'Noto Sans Devanagari', 'Arial'; font-size: 14px; }")

    window = HindiEditor()
    window.show()
    try: ret=app.exec()
    except:
        ret=1
        shutil.rmtree(window.tempfolder)
    sys.exit(ret)
