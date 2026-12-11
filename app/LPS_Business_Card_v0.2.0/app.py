#!/usr/bin/env python3
"""Linux Photo Studio — Business Card standalone development module."""
import json, math, sys
from pathlib import Path
from PySide6.QtCore import Qt, QRectF, QSizeF, QPointF, QMarginsF, Signal
from PySide6.QtGui import (QColor, QBrush, QPen, QFont, QPixmap, QPainter, QImage,
                           QPageSize, QPageLayout, QPdfWriter, QTransform, QPainterPath)
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QGridLayout, QFormLayout, QGroupBox, QLabel, QPushButton, QComboBox, QSpinBox,
    QDoubleSpinBox, QSlider, QCheckBox, QLineEdit, QTextEdit, QFileDialog, QColorDialog,
    QMessageBox, QGraphicsScene, QGraphicsView, QGraphicsTextItem, QGraphicsPixmapItem,
    QGraphicsRectItem, QGraphicsPathItem, QGraphicsItem, QTabWidget, QListWidget, QListWidgetItem, QScrollArea,
    QDialog, QDialogButtonBox, QSplitter, QFrame, QAbstractItemView, QStackedWidget, QSizePolicy)
from PySide6.QtPrintSupport import QPrinter, QPrintDialog
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parent
MM = 4.0  # scene units per millimetre; scene renders at any export resolution
SIZES = {'Australia 90 × 55 mm': (90,55), 'International 85 × 55 mm': (85,55),
         'US 89 × 51 mm': (89,51)}

def button(text, fn):
    b=QPushButton(text); b.clicked.connect(fn); return b


def pattern_image(path, width=160, height=100):
    if not path or not Path(path).is_file(): return QImage()
    if Path(path).suffix.lower()=='.svg':
        renderer=QSvgRenderer(str(path))
        if not renderer.isValid(): return QImage()
        im=QImage(width,height,QImage.Format_ARGB32_Premultiplied); im.fill(Qt.transparent)
        p=QPainter(im); renderer.render(p,QRectF(0,0,width,height)); p.end(); return im
    return QImage(str(path))


from lps_shared.text_editor import TextItem, system_font_selector, ObjectHandleView


class PictureItem(QGraphicsPixmapItem):
    def __init__(self, path, width=150):
        self.path=str(path)
        px=QPixmap(self.path)
        if px.isNull(): raise ValueError('Unable to open image: '+self.path)
        super().__init__(px)
        self.setTransformationMode(Qt.SmoothTransformation)
        # Set the pivot before scaling, positioning or rotating the image.
        # Changing it later causes the first rotation to jump on the card.
        self.setTransformOriginPoint(self.boundingRect().center())
        self.setScale(width/max(1,px.width()))
        self.setFlags(QGraphicsItem.ItemIsMovable | QGraphicsItem.ItemIsSelectable)
        self.setZValue(4)
    def serialize(self):
        return {'type':'image','path':self.path,'x':self.x(),'y':self.y(),
                'scale':self.scale(),'rotation':self.rotation()}


class CardView(ObjectHandleView):
    def __init__(self,scene):
        super().__init__(scene)
        self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing)
        self.setDragMode(QGraphicsView.RubberBandDrag)
        self.setStyleSheet('background:#dce3eb; border:1px solid #b6c3d1')
    def mousePressEvent(self,event):
        # End any active in-card editing when clicking another object or the canvas.
        target = self.itemAt(event.pos())
        for item in self.scene().items():
            if isinstance(item, TextItem) and item is not target:
                item.finish_editing()
        super().mousePressEvent(event)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        self.fitInView(self.scene().sceneRect().adjusted(-32,-32,32,32),Qt.KeepAspectRatio)


class CardEditor(QWidget):
    def __init__(self):
        super().__init__()
        self.size_mm=(90,55); self.bg='#ffffff'; self.pattern=''; self.pattern_mode='Fill Card'; self.pattern_scale=100
        self.border_style='None'; self.border_color='#334155'; self.border_width=0.5; self.border_inset=3.0
        self.scene=QGraphicsScene(self)
        self.view=CardView(self.scene)
        lay=QVBoxLayout(self); lay.setContentsMargins(0,0,0,0); lay.addWidget(self.view)
        self.reset_scene()
    def reset_scene(self):
        self.scene.clear()
        # QGraphicsScene.clear() deletes the underlying C++ items.
        # Discard Python wrappers before refresh_decoration can inspect them.
        for name in ('pattern_item', 'border_item', 'inner_border'):
            if hasattr(self, name):
                delattr(self, name)
        w,h=self.size_mm[0]*MM,self.size_mm[1]*MM
        self.paper=QGraphicsRectItem(0,0,w,h)
        self.paper.setPen(QPen(Qt.NoPen)); self.paper.setBrush(QBrush(QColor(self.bg)))
        self.paper.setZValue(-100); self.scene.addItem(self.paper)
        self.scene.setSceneRect(0,0,w,h)
        self.refresh_decoration()
    def refresh_decoration(self):
        w,h=self.size_mm[0]*MM,self.size_mm[1]*MM
        self.paper.setRect(0,0,w,h); self.scene.setSceneRect(0,0,w,h)
        self.paper.setBrush(QBrush(QColor(self.bg)))
        if hasattr(self,'pattern_item') and self.pattern_item.scene(): self.scene.removeItem(self.pattern_item)
        self.pattern_item=QGraphicsPixmapItem(); self.pattern_item.setZValue(-90)
        if self.pattern:
            im=pattern_image(self.pattern, max(64,int(w*self.pattern_scale/100)), max(64,int(h*self.pattern_scale/100)))
            if not im.isNull():
                if self.pattern_mode=='Repeat Pattern':
                    tiled=QImage(int(w),int(h),QImage.Format_ARGB32_Premultiplied); tiled.fill(QColor(self.bg))
                    p=QPainter(tiled); p.drawTiledPixmap(tiled.rect(),QPixmap.fromImage(im)); p.end()
                    self.pattern_item.setPixmap(QPixmap.fromImage(tiled))
                else:
                    px=QPixmap.fromImage(im).scaled(int(w),int(h),Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
                    self.pattern_item.setPixmap(px)
        self.scene.addItem(self.pattern_item)
        if hasattr(self,'border_item') and self.border_item.scene(): self.scene.removeItem(self.border_item)
        self.border_item=QGraphicsPathItem(); self.border_item.setZValue(20)
        self.border_item.setAcceptedMouseButtons(Qt.NoButton)
        self.border_item.setBrush(Qt.NoBrush)
        if self.border_style!='None':
            inset=self.border_inset*MM
            border_rect=QRectF(inset,inset,max(0,w-2*inset),max(0,h-2*inset))
            path=QPainterPath()
            if self.border_style=='Rounded':
                radius=min(5*MM, border_rect.width()/5, border_rect.height()/5)
                path.addRoundedRect(border_rect,radius,radius)
            else: path.addRect(border_rect)
            self.border_item.setPath(path)
            style={'Solid':Qt.SolidLine,'Dashed':Qt.DashLine,'Dotted':Qt.DotLine,
                   'Double':Qt.SolidLine,'Rounded':Qt.SolidLine}.get(self.border_style,Qt.SolidLine)
            pen=QPen(QColor(self.border_color),max(0.5,self.border_width*MM),style)
            self.border_item.setPen(pen)
        else: self.border_item.setPen(Qt.NoPen)
        self.scene.addItem(self.border_item)
        if hasattr(self,'inner_border') and self.inner_border.scene(): self.scene.removeItem(self.inner_border)
        self.inner_border=QGraphicsRectItem(); self.inner_border.setZValue(20)
        self.inner_border.setAcceptedMouseButtons(Qt.NoButton)
        if self.border_style=='Double':
            i=(self.border_inset+1.2)*MM
            self.inner_border.setRect(i,i,max(0,w-2*i),max(0,h-2*i))
            self.inner_border.setPen(QPen(QColor(self.border_color),max(.5,self.border_width*MM)))
        else: self.inner_border.setPen(Qt.NoPen)
        self.scene.addItem(self.inner_border)
        self.view.fitInView(self.scene.sceneRect().adjusted(-32,-32,32,32),Qt.KeepAspectRatio)
    def content_items(self):
        return [x for x in self.scene.items() if isinstance(x,(TextItem,PictureItem))]
    def selected(self):
        return next((x for x in self.scene.selectedItems() if isinstance(x,(TextItem,PictureItem))),None)
    def serialize(self):
        return {'size':list(self.size_mm),'bg':self.bg,'pattern':self.pattern,
                'pattern_mode':self.pattern_mode,'pattern_scale':self.pattern_scale,
                'border_style':self.border_style,'border_color':self.border_color,
                'border_width':self.border_width,'border_inset':self.border_inset,
                'items':[x.serialize() for x in self.content_items()]}
    def restore(self,data):
        self.size_mm=tuple(data.get('size',(90,55)))
        defaults = {
            'bg': '#ffffff',
            'pattern': '',
            'pattern_mode': 'Fill Card',
            'pattern_scale': 100,
            'border_style': 'None',
            'border_color': '#334155',
            'border_width': 0.5,
            'border_inset': 3.0,
        }
        for k, default in defaults.items():
            setattr(self, k, data.get(k, default))
        self.reset_scene()
        missing=[]
        for d in reversed(data.get('items',[])):
            try:
                if d['type']=='text':
                    x=TextItem(d['text'],int(d.get('size',16)),d.get('color','#17324d'))
                    f=x.font(); f.setFamily(d.get('font','DejaVu Sans')); f.setPointSizeF(float(d.get('size',16)))
                    f.setBold(d.get('bold',False)); f.setItalic(d.get('italic',False)); f.setUnderline(d.get('underline',False)); x.apply_character_style(font=f, color=d.get('color','#17324d'))
                    x.apply_alignment(d.get('alignment','Left'))
                    x.setTransformOriginPoint(x.boundingRect().center()); x.setRotation(d.get('rotation',0))
                    x.setTextInteractionFlags(Qt.NoTextInteraction)
                else:
                    x=PictureItem(d['path']); x.setScale(d.get('scale',x.scale())); x.setRotation(d.get('rotation',0))
                x.setPos(d.get('x',0),d.get('y',0)); self.scene.addItem(x)
            except (OSError,ValueError,KeyError) as e: missing.append(str(e))
        return missing
    def render_to(self,painter,target):
        # Card scene is clipped to the card bounds. Selection decorations are not printed.
        for x in self.scene.selectedItems(): x.setSelected(False)
        self.scene.render(painter,target,QRectF(0,0,self.size_mm[0]*MM,self.size_mm[1]*MM),Qt.IgnoreAspectRatio)


def standard_colour(current, title, parent=None):
    """One shared colour selector: the system palette, with custom colours."""
    return QColorDialog.getColor(QColor(current), parent, title)


from lps_shared.background_dialog import BackgroundDialog


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle('LPS — Business Card Studio')
        self.resize(1390,790); self.project_path=None
        central=QWidget(); self.setCentralWidget(central); root=QVBoxLayout(central)
        root.setContentsMargins(6,6,6,6); root.setSpacing(6)
        self.page_title=QLabel('BUSINESS CARD STUDIO — Card Selection')
        self.page_title.setStyleSheet('font-weight:bold;font-size:20px;color:white;background:#173654;padding:10px;border-radius:6px')
        root.addWidget(self.page_title)
        root.addWidget(QLabel('Edit on the card • Drag objects to position'))
        # The same live editor remains visible on both steps.
        body=QHBoxLayout(); body.setSpacing(6); root.addLayout(body,1)
        self.control_pages=QStackedWidget(); body.addWidget(self.control_pages, 3)
        def control_page(project_header=False):
            scroll=QScrollArea(); scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            panel=QWidget(); outer=QVBoxLayout(panel); outer.setContentsMargins(3,3,3,3); outer.setSpacing(16)
            layout=QHBoxLayout(); layout.setSpacing(6)
            if project_header:
                self.project_header=outer
            outer.addLayout(layout,1)
            left=QVBoxLayout(); right=QVBoxLayout()
            layout.addLayout(left,1); layout.addLayout(right,1)
            scroll.setWidget(panel); self.control_pages.addWidget(scroll)
            return left,right
        select_left,select_middle=control_page(project_header=True)
        design_left,design_middle=control_page()
        design_middle.parent().setStretch(1,0)
        design_middle.setContentsMargins(0,0,0,0)
        project=QGroupBox('Your Project'); pl=QGridLayout(project)
        pl.addWidget(button('Open Project',self.open_project),0,0,1,2)
        pl.addWidget(button('Save',self.save_project),1,0); pl.addWidget(button('Save As…',self.save_as),1,1)
        self.project_name=QLabel('Project: Untitled'); self.project_name.setWordWrap(True)
        pl.addWidget(self.project_name,2,0,1,2)
        pl.addWidget(button('New Project',self.new_project),3,0,1,2)
        self.project_header.insertWidget(0,project)
        cardbox=QGroupBox('Card size & templates'); cl=QVBoxLayout(cardbox)
        self.sizebox=QComboBox(); self.sizebox.addItems(SIZES); self.sizebox.currentTextChanged.connect(self.change_size)
        cl.addWidget(self.sizebox)
        self.templates=QComboBox(); self.templates.addItems(['Blank card','Professional blue','Elegant minimal','Fresh green','Warm creative','Photo accent'])
        cl.addWidget(self.templates); cl.addWidget(button('Apply template',self.apply_template))
        select_left.addWidget(cardbox)
        textbox=QGroupBox('Text'); tl=QVBoxLayout(textbox)
        tl.addWidget(button('＋ Add text',self.add_text))
        self.textedit=QTextEdit(); self.textedit.setPlaceholderText('Selected text content (multiple lines supported)'); self.textedit.setFixedHeight(70); tl.addWidget(self.textedit)
        tl.addWidget(button('Update text',self.update_text))
        fontrow=QHBoxLayout(); self.fontbox=system_font_selector()
        self.fontsize=QSpinBox(); self.fontsize.setRange(6,80); self.fontsize.setValue(16)
        tl.addWidget(QLabel('Font:')); tl.addWidget(self.fontbox)
        fontrow.addWidget(QLabel('Size:')); fontrow.addWidget(self.fontsize,1); tl.addLayout(fontrow)
        stylerow=QHBoxLayout(); self.bold=QCheckBox('Bold'); self.italic=QCheckBox('Italic')
        stylerow.addWidget(self.bold); stylerow.addWidget(self.italic)
        self.underline=QCheckBox('Underline'); stylerow.addWidget(self.underline)
        self.alignment=QComboBox(); self.alignment.addItems(['Left','Centre','Right'])
        tl.addWidget(QLabel('Alignment:')); tl.addWidget(self.alignment)
        tl.addLayout(stylerow); tl.addWidget(button('Text colour…',self.text_color))
        tl.addWidget(button('Apply font',self.apply_font)); design_left.addWidget(textbox)
        imagebox=QGroupBox('Object Controls'); il=QVBoxLayout(imagebox)
        il.addWidget(button('Add image…',self.add_image))
        transform=QHBoxLayout(); transform.addWidget(button('− Smaller',lambda:self.scale_selected(.9)))
        transform.addWidget(button('＋ Larger',lambda:self.scale_selected(1.1))); il.addLayout(transform)
        rotate=QHBoxLayout(); rotate.addWidget(button('↶ Rotate −15°',lambda:self.rotate_selected(-15)))
        rotate.addWidget(button('↷ Rotate +15°',lambda:self.rotate_selected(15))); il.addLayout(rotate)
        il.addWidget(button('Delete object',self.delete_selected)); self.object_controls=imagebox
        bgbox=QGroupBox('Background & border'); bl=QVBoxLayout(bgbox)
        bl.addWidget(button('Colours &\nPatterns…',self.background))
        border_hint=QLabel('Border (independent of background):'); border_hint.setWordWrap(True); bl.addWidget(border_hint)
        self.borderstyle=QComboBox(); self.borderstyle.addItems(['None','Solid','Double','Rounded','Dashed','Dotted'])
        self.borderstyle.currentTextChanged.connect(self.border_changed); bl.addWidget(self.borderstyle)
        br=QVBoxLayout(); self.borderwidth=QDoubleSpinBox(); self.borderwidth.setRange(.2,3); self.borderwidth.setSingleStep(.2)
        self.borderwidth.setValue(.5); self.borderwidth.setSuffix(' mm'); self.borderwidth.valueChanged.connect(self.border_changed)
        self.borderinset=QDoubleSpinBox(); self.borderinset.setRange(2,10); self.borderinset.setValue(3)
        self.borderinset.setSuffix(' mm inset'); self.borderinset.valueChanged.connect(self.border_changed)
        br.addWidget(self.borderwidth); br.addWidget(self.borderinset); bl.addLayout(br)
        bl.addWidget(button('Border colour…',self.border_color)); select_middle.addWidget(bgbox)
        output=QGroupBox('Print & export'); ol=QVBoxLayout(output)
        self.sheetbox=QComboBox(); self.sheetbox.addItems(['A4 portrait','A4 landscape','US Letter portrait'])
        ol.addWidget(self.sheetbox)
        self.gap=QDoubleSpinBox(); self.gap.setRange(0,10); self.gap.setValue(3); self.gap.setSuffix(' mm card gap')
        ol.addWidget(self.gap)
        self.cuts=QCheckBox('Show crop marks'); self.cuts.setChecked(True); ol.addWidget(self.cuts)
        print_hint=QLabel('Front and back export separately.\nTest alignment before duplex printing.'); print_hint.setWordWrap(True); ol.addStretch(1)
        self.output_panel=QScrollArea(); self.output_panel.setWidgetResizable(True)
        self.output_panel.setWidget(output)
        self.output_panel.setMinimumWidth(output.minimumSizeHint().width()+24)
        for column in (select_left,select_middle,design_left,design_middle): column.addStretch(1)
        # Distinct soft section colours; controls remain legible in light/dark desktop themes.
        section_themes = (
            (project, '#e8f2fd', '#245b87', '#c5e0f8', '#b2d4f1'),
            (cardbox, '#e9f4ec', '#286543', '#c9e7d1', '#b3dcc0'),
            (textbox, '#fff5d9', '#80601b', '#f6dfa1', '#edce7d'),
            (imagebox, '#f1eafd', '#65438c', '#ddcbf4', '#cdb4ed'),
            (bgbox, '#fcece7', '#984e39', '#f5d1c3', '#ebbaa7'),
            (output, '#e5f3f3', '#28646a', '#bde2e3', '#a5d5d7'),
        )
        for group, pale, heading, normal, hover in section_themes:
            group.setStyleSheet(f'''QGroupBox {{background:{pale}; border:2px solid {normal};
                border-radius:7px; margin-top:13px; padding:8px 5px 5px 5px;
                font-weight:bold; color:{heading};}}
                QGroupBox::title {{subcontrol-origin:margin; left:10px; padding:0 5px;
                background:{pale}; color:{heading};}}
                QGroupBox QPushButton {{background:{normal}; color:#172b39;
                border:1px solid {heading}; border-radius:4px; padding:5px; min-height:28px;
                font-weight:600;}}
                QGroupBox QPushButton:hover {{background:{hover};}}
                QGroupBox QPushButton:pressed {{background:{heading}; color:white;}}
                QGroupBox QLabel, QGroupBox QCheckBox {{color:#24313b; font-weight:normal;}}
                QGroupBox QComboBox, QGroupBox QSpinBox, QGroupBox QDoubleSpinBox,
                QGroupBox QTextEdit {{background:#ffffff; color:#172b39;
                border:1px solid {normal}; border-radius:3px;}}
            ''')
        self.tabs=QTabWidget(); self.front=CardEditor(); self.back=CardEditor()
        self.tabs.addTab(self.front,'FRONT'); self.tabs.addTab(self.back,'BACK'); self.tabs.currentChanged.connect(self.sync_controls)
        self.tabs.setMinimumWidth(180)
        preview_panel=QWidget(); preview_layout=QVBoxLayout(preview_panel)
        preview_layout.setContentsMargins(0,0,0,0)
        preview_layout.addWidget(self.tabs,1)
        preview_layout.addWidget(self.object_controls,0)
        self.print_hint=print_hint
        preview_layout.addWidget(self.print_hint)
        self.print_buttons=QWidget(); print_row=QHBoxLayout(self.print_buttons)
        print_row.setContentsMargins(0,0,0,0); print_row.addStretch(1)
        print_row.addWidget(button('Print to PDF',self.export_pdf))
        print_row.addWidget(button('Print',self.print_sheet))
        preview_layout.addWidget(self.print_buttons)
        body.addWidget(preview_panel,5)
        body.addWidget(self.output_panel, 2)
        nav=QHBoxLayout(); root.addLayout(nav)
        self.previous_button=button('← Back to Card Selection',lambda:self.show_step(0))
        self.next_button=button('Continue →',lambda:self.show_step(1))
        for nav_button in (self.previous_button,self.next_button):
            nav_button.setStyleSheet('QPushButton {background:#245b87;color:white;border:1px solid #173654;border-radius:4px;padding:8px;font-weight:600;} QPushButton:hover {background:#3677a8;}')
        nav.addWidget(self.previous_button); nav.addStretch(1); nav.addWidget(self.next_button)
        self.show_step(0)
        self.statusBar().showMessage('Business Card Studio — Ready')
        self._syncing_text = False
        self._active_text = None
        for ed in (self.front,self.back):
            ed.scene.selectionChanged.connect(self.selection_changed)
            ed.view.object_transformed.connect(self.selection_changed)
        self.textedit.textChanged.connect(self.panel_text_changed)
        self.fontbox.currentFontChanged.connect(self.apply_font)
        self.fontsize.valueChanged.connect(self.apply_font)
        self.alignment.currentTextChanged.connect(self.apply_font)
        for control in (self.bold, self.italic, self.underline):
            control.toggled.connect(self.apply_font)
        self.apply_template()
    def show_step(self,index):
        self.control_pages.setCurrentIndex(index)
        self.output_panel.setVisible(index==1)
        self.object_controls.setVisible(index==1)
        self.print_hint.setVisible(index==1)
        self.print_buttons.setVisible(index==1)
        self.previous_button.setVisible(index==1)
        self.next_button.setVisible(index==0)
        self.page_title.setText('BUSINESS CARD STUDIO — '+('Card Selection' if index==0 else 'Design & Printing'))
    def current(self): return self.front if self.tabs.currentIndex()==0 else self.back
    def track_text(self, item):
        # A document belongs to its item, and emits changes from direct card editing.
        if not getattr(item, '_lps_connected', False):
            item.document().contentsChanged.connect(lambda obj=item: self.card_text_changed(obj))
            item._lps_connected = True

    def card_text_changed(self, item):
        if self._syncing_text or item is not self._active_text:
            return
        self._syncing_text = True
        self.textedit.setPlainText(item.toPlainText())
        self._syncing_text = False

    def panel_text_changed(self):
        item = self._active_text
        if self._syncing_text or not isinstance(item, TextItem):
            return
        # The left editor is an equal editing route, updating the selected card text.
        value = self.textedit.toPlainText()
        if value == item.toPlainText():
            return
        self._syncing_text = True
        font, colour = item.font(), item.defaultTextColor()
        item.setPlainText(value)
        item.apply_character_style(font=font, color=colour)
        item.apply_alignment(item.alignment_name())
        self._syncing_text = False

    def selection_changed(self):
        x=self.current().selected()
        if self._active_text is not x and isinstance(self._active_text, TextItem):
            from shiboken6 import isValid
            if isValid(self._active_text):
                self._active_text.finish_editing()
        self._active_text = x if isinstance(x, TextItem) else None
        if isinstance(x,TextItem):
            self.track_text(x)
            self._syncing_text = True
            self.textedit.setPlainText(x.toPlainText())
            self.fontbox.setCurrentFont(x.font())
            self.fontsize.setValue(max(6,int(x.font().pointSizeF())))
            self.bold.setChecked(x.font().bold()); self.italic.setChecked(x.font().italic())
            self.underline.setChecked(x.font().underline()); self.alignment.setCurrentText(x.alignment_name())
            self._syncing_text = False
        else:
            self._syncing_text = True
            self.textedit.clear()
            self._syncing_text = False

    def sync_controls(self):
        self.selection_changed()
        e = self.current()
        controls = (self.borderstyle, self.borderwidth, self.borderinset)
        previous = [control.blockSignals(True) for control in controls]
        try:
            self.borderstyle.setCurrentText(e.border_style)
            self.borderwidth.setValue(e.border_width)
            self.borderinset.setValue(e.border_inset)
        finally:
            for control, state in zip(controls, previous):
                control.blockSignals(state)
        self.sizebox.blockSignals(True)
        for name,sz in SIZES.items():
            if sz==tuple(e.size_mm): self.sizebox.setCurrentText(name); break
        self.sizebox.blockSignals(False)
    def change_size(self):
        e=self.current(); e.size_mm=SIZES[self.sizebox.currentText()]; e.refresh_decoration()
    def add_text(self,text=None,x=30,y=25,size=16,color='#17324d',bold=False):
        e=self.current(); it=TextItem(text or 'Double-click to edit',size,color)
        f=it.font()
        f.setBold(bold)
        it.apply_character_style(font=f)
        it.setTextWidth(-1)
        it.adjustSize()
        it.apply_alignment('Left')
        it.setPos(x,y)
        it.setTextInteractionFlags(Qt.NoTextInteraction); e.scene.addItem(it)
        self.track_text(it)
        e.scene.clearSelection(); it.setSelected(True)
        return it
    def update_text(self):
        it=self.current().selected()
        if isinstance(it,TextItem):
            self.panel_text_changed()
    def text_color(self):
        it=self.current().selected()
        if isinstance(it,TextItem):
            colour=standard_colour(it.defaultTextColor().name(), 'Text colour', self)
            if colour.isValid(): it.apply_character_style(color=colour)
    def apply_font(self, *_):
        if self._syncing_text: return
        it=self.current().selected()
        if not isinstance(it,TextItem): return
        self._syncing_text = True
        try:
            f=self.fontbox.currentFont(); f.setPointSize(self.fontsize.value())
            f.setBold(self.bold.isChecked()); f.setItalic(self.italic.isChecked()); f.setUnderline(self.underline.isChecked())
            it.apply_character_style(font=f)
            it.apply_alignment(self.alignment.currentText())
        finally:
            self._syncing_text = False
    def add_image(self):
        from lps_shared.thumbnail_browser import choose_image
        path = choose_image(self)
        if not path: return
        try:
            it=PictureItem(path,125)
            self.current().scene.addItem(it)
            # Centre the *visible, transformed* image inside the card.
            # QGraphicsItem.pos() is not the visual top-left when the pixmap
            # is scaled around its centre.
            card=self.current()
            desired=QPointF(card.size_mm[0]*MM/2, card.size_mm[1]*MM/2)
            actual=it.sceneBoundingRect().center()
            it.setPos(it.pos() + desired - actual)
            self.current().scene.clearSelection(); it.setSelected(True)
        except ValueError as ex: QMessageBox.warning(self,'Image',str(ex))
    def scale_selected(self,factor):
        it=self.current().selected()
        if isinstance(it,PictureItem):
            centre=it.sceneBoundingRect().center()
            it.setScale(max(.01,min(10,it.scale()*factor)))
            it.setPos(it.pos()+centre-it.sceneBoundingRect().center())
        elif isinstance(it,TextItem):
            f=it.font(); f.setPointSizeF(max(6,min(90,f.pointSizeF()*factor))); it.apply_character_style(font=f)
            self.selection_changed()
    def rotate_selected(self,deg):
        it=self.current().selected()
        if it:
            # Preserve the visible centre in scene coordinates for each turn.
            centre=it.sceneBoundingRect().center()
            if isinstance(it, TextItem) and it.transformOriginPoint().isNull():
                it.setTransformOriginPoint(it.boundingRect().center())
            it.setRotation(it.rotation()+deg)
            it.setPos(it.pos()+centre-it.sceneBoundingRect().center())
    def delete_selected(self):
        it=self.current().selected()
        if it: self.current().scene.removeItem(it)
    def background(self): BackgroundDialog(self.current(), self, surface="Card").exec()
    def border_changed(self):
        e=self.current(); e.border_style=self.borderstyle.currentText(); e.border_width=self.borderwidth.value()
        e.border_inset=self.borderinset.value(); e.refresh_decoration()
    def border_color(self):
        e=self.current(); colour=standard_colour(e.border_color, 'Border colour', self)
        if colour.isValid(): e.border_color=colour.name(); e.refresh_decoration()
    def apply_template(self):
        e=self.current(); name=self.templates.currentText()
        if e.content_items():
            if QMessageBox.question(self,'Replace card side?',
                'Applying a template replaces objects on the CURRENT side. Continue?')!=QMessageBox.Yes: return
        e.bg='#ffffff'; e.pattern=''; e.border_style='None'; e.border_color='#334155'
        e.reset_scene(); w=e.size_mm[0]*MM
        if name=='Blank card': return
        if name=='Professional blue':
            e.border_style='Solid'; e.border_color='#1d4e7a'; e.border_width=.65
            self.add_text('YOUR NAME',25,22,24,'#173c63',True)
            self.add_text('Position / Company',26,78,12,'#386b91')
            self.add_text('phone  •  email  •  website',26,156,10,'#334155')
        elif name=='Elegant minimal':
            e.border_style='Double'; e.border_color='#9b8a68'; e.border_width=.3
            self.add_text('YOUR NAME',32,44,22,'#373737',True)
            self.add_text('BUSINESS  •  SERVICES',35,108,10,'#6d6254')
            self.add_text('contact@example.com',35,154,10,'#4d4d4d')
        elif name=='Fresh green':
            e.bg='#f2f8f0'; e.border_style='Solid'; e.border_color='#5a9368'
            self.add_text('YOUR NAME',28,30,23,'#235c3a',True)
            self.add_text('Your business',30,90,13,'#477454')
            self.add_text('Phone  •  Email  •  Web',30,158,10,'#31543b')
        elif name=='Warm creative':
            e.bg='#fff7ed'; e.border_style='Rounded'; e.border_color='#d98b52'; e.border_width=.8
            self.add_text('YOUR NAME',30,34,24,'#9c4c2e',True)
            self.add_text('Creative professional',32,99,13,'#8d6653')
            self.add_text('hello@example.com',32,160,10,'#705448')
        else:
            e.bg='#f8fafc'; e.border_style='Solid'; e.border_color='#7891aa'
            self.add_text('YOUR NAME',25,26,23,'#234c71',True)
            self.add_text('Add your logo or photo →',25,94,12,'#56728b')
            self.add_text('Phone  •  Email',25,161,10,'#34536a')
        e.refresh_decoration(); self.sync_controls()
    def new_project(self):
        if QMessageBox.question(self,'New project','Start a new project? Unsaved changes will be lost.')!=QMessageBox.Yes:return
        self.front.restore({})
        self.back.restore({})
        self.project_path = None
        self.project_name.setText('Project: Untitled')
        self.templates.setCurrentIndex(0)
        self.sync_controls()
        self.statusBar().showMessage('New blank card project')
    def save_project(self):
        if not self.project_path: return self.save_as()
        data={'format':'LPS-BusinessCard','version':1,'front':self.front.serialize(),'back':self.back.serialize()}
        try:
            Path(self.project_path).write_text(json.dumps(data,indent=2),encoding='utf-8')
            self.project_name.setText('Project: '+Path(self.project_path).name)
            self.statusBar().showMessage('Saved: '+self.project_path)
        except OSError as e: QMessageBox.critical(self,'Save failed',str(e))
    def save_as(self):
        p,_=QFileDialog.getSaveFileName(self,'Save business card project',str(Path.home()/'Documents'/'BusinessCard.lpscard'),
                                        'LPS Business Card (*.lpscard)')
        if p: self.project_path=p if p.endswith('.lpscard') else p+'.lpscard'; self.save_project()
    def open_project(self):
        p,_=QFileDialog.getOpenFileName(self,'Open business card project',str(Path.home()/'Documents'),
                                        'LPS Business Card (*.lpscard)')
        if not p:return
        try:
            data=json.loads(Path(p).read_text(encoding='utf-8'))
            if data.get('format')!='LPS-BusinessCard':raise ValueError('Not an LPS business card project')
            missing=self.front.restore(data['front'])+self.back.restore(data['back'])
            self.project_path=p; self.sync_controls()
            self.project_name.setText('Project: '+Path(p).name)
            self.statusBar().showMessage(f'Opened project: {Path(p).name}')
            if missing: QMessageBox.warning(self,'Missing images','Some referenced images could not be loaded:\n'+'\n'.join(missing[:6]))
        except (OSError,ValueError,KeyError) as ex: QMessageBox.critical(self,'Open failed',str(ex))
    def sheet_info(self):
        t=self.sheetbox.currentText()
        if t.startswith('A4'): return (210,297) if 'portrait' in t else (297,210)
        return (215.9,279.4)
    def render_sheet(self,painter,page_px,ed):
        sw,sh=self.sheet_info(); cw,ch=ed.size_mm; gap=self.gap.value(); margin=8
        cols=max(1,int((sw-2*margin+gap)//(cw+gap)))
        rows=max(1,int((sh-2*margin+gap)//(ch+gap)))
        if cw>sw-2*margin or ch>sh-2*margin: raise ValueError('Card size exceeds the printable sheet area.')
        sx=page_px.width()/sw; sy=page_px.height()/sh
        left=(sw-(cols*cw+(cols-1)*gap))/2
        top=(sh-(rows*ch+(rows-1)*gap))/2
        from lps_shared.crop_marks import draw_crop_marks

        card_rectangles = []
        painter.save(); painter.setRenderHint(QPainter.Antialiasing,True)
        for r in range(rows):
            for c in range(cols):
                x=(left+c*(cw+gap))*sx; y=(top+r*(ch+gap))*sy
                target=QRectF(x,y,cw*sx,ch*sy)
                painter.save(); painter.setClipRect(target); ed.render_to(painter,target); painter.restore()
                card_rectangles.append(target)

        if self.cuts.isChecked():
            draw_crop_marks(painter, card_rectangles, sx, sy)
        painter.restore()
        return cols*rows
    def export_pdf(self):
        path,_=QFileDialog.getSaveFileName(self,'Export business card sheet',str(Path.home()/'Documents'/'business_cards.pdf'),
                                           'PDF (*.pdf)')
        if not path:return
        if not path.lower().endswith('.pdf'):path+='.pdf'
        try:
            sw,sh=self.sheet_info(); writer=QPdfWriter(path); writer.setResolution(300)
            writer.setPageSize(QPageSize(QSizeF(sw,sh),QPageSize.Millimeter))
            writer.setPageMargins(QMarginsF(0,0,0,0),QPageLayout.Millimeter)
            painter=QPainter(writer)
            if not painter.isActive(): raise OSError('Could not start PDF writer')
            try:
                n=self.render_sheet(painter,QRectF(0,0,writer.width(),writer.height()),self.current())
            finally: painter.end()
            self.statusBar().showMessage(f'Exported {n} cards per sheet: {path}')
            QMessageBox.information(self,'PDF exported',f'Created {n} cards on one sheet.\n{path}\n\nPrint at 100% / Actual size. Verify alignment before cutting.')
        except Exception as ex: QMessageBox.critical(self,'PDF export failed',str(ex))
    def print_sheet(self):
        from PySide6.QtWidgets import QFormLayout, QDialogButtonBox, QSpinBox
        from printer_discovery import discover_printers, preferred_printer
        from common_print_controls import bind_settings
        from media_translator import resolve_media
        from printer_readiness import check_printer_readiness, print_confirmation
        from print_job import prepare_print_job, submit_print_job
        from tempfile import TemporaryDirectory
        dialog=QDialog(self); dialog.setWindowTitle('Business Cards — Print Settings')
        form=QFormLayout(dialog)
        printer=QComboBox(); media=QComboBox(); quality=QComboBox(); copies=QSpinBox(); copies.setRange(1,99)
        paper='A4' if self.sheetbox.currentText().startswith('A4') else 'Letter'
        printers=[p for p in discover_printers() if resolve_media(p['name'],paper,p['media_sizes'])]
        for p in printers: printer.addItem(p['name'],p)
        printer.setCurrentText(preferred_printer(printers) or '')
        bind_settings(printer,media,quality)
        form.addRow('Printer:',printer); form.addRow('Paper size:',QLabel(paper)); form.addRow('Paper type:',media); form.addRow('Print quality:',quality); form.addRow('Copies:',copies)
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel); buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); form.addRow(buttons)
        if dialog.exec()!=QDialog.Accepted:return
        try:
            selected=printer.currentData()
            if not selected: raise ValueError('No compatible printer selected')
            name=selected['name']; size=resolve_media(name,paper,selected['media_sizes'])
            readiness=check_printer_readiness(name)
            if not readiness['ready']: raise ValueError('; '.join(readiness['problems']))
            with TemporaryDirectory(prefix='lps_cards_') as directory:
                path=str(Path(directory)/'cards.pdf'); sw,sh=self.sheet_info()
                writer=QPdfWriter(path); writer.setResolution(300)
                writer.setPageSize(QPageSize(QSizeF(sw,sh),QPageSize.Millimeter)); writer.setPageMargins(QMarginsF(0,0,0,0),QPageLayout.Millimeter)
                painter=QPainter(writer)
                if not painter.isActive(): raise OSError('Could not start PDF writer')
                try: self.render_sheet(painter,QRectF(0,0,writer.width(),writer.height()),self.current())
                finally: painter.end()
                del painter,writer
                job=prepare_print_job(path,name,size,media.currentData(),quality.currentData(),copies.value())
                submit_print_job(job)
            QMessageBox.information(self,'Printing',print_confirmation('Print job submitted.', readiness))
        except Exception as ex: QMessageBox.critical(self,'Printing failed',str(ex))


def main():
    app=QApplication(sys.argv); app.setStyle('Fusion')
    w=MainWindow(); w.show(); sys.exit(app.exec())
if __name__=='__main__':main()
