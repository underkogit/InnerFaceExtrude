import bpy
import bmesh
from mathutils import Vector

bl_info = {
    "name": "Inner Face Extrude",
    "author": "UnderKo",
    "version": (1, 2),
    "blender": (3, 0, 0),
    "location": "View3D > Sidebar > Tool",
    "description": "Creates an inner face and extrudes it inward",
    "category": "Mesh",
}

# Main operator


class INNER_FACE_EXTRUDE_OT_operator(bpy.types.Operator):
    bl_idname = "mesh.inner_face_extrude"
    bl_label = "Inner Face Extrude"
    bl_description = "Creates an inner face and extrudes it inward"
    bl_options = {'REGISTER', 'UNDO'}

    inset_thickness: bpy.props.FloatProperty(
        name="Inset Thickness",
        description="Offset from face edges",
        default=0.1,
        min=0.001,
        max=10.0,
        step=0.1,
        precision=3
    )

    extrude_depth: bpy.props.FloatProperty(
        name="Extrude Depth",
        description="Extrusion depth inward",
        default=0.3,
        min=0.001,
        max=10.0,
        step=0.1,
        precision=3
    )

    @classmethod
    def poll(cls, context):
        return (context.active_object is not None and
                context.active_object.type == 'MESH' and
                context.active_object.mode == 'EDIT')

    def execute(self, context):
        try:
            obj = context.active_object
            mesh = obj.data

            # Switch to edit mode and get bmesh
            bpy.ops.object.mode_set(mode='EDIT')
            bm = bmesh.from_edit_mesh(mesh)

            # Get selected faces
            selected_faces = [f for f in bm.faces if f.select]

            if not selected_faces:
                self.report({'WARNING'}, "Select at least one face")
                return {'CANCELLED'}

            # Save selection
            bm.select_flush(True)

            # Method 1: Try to use inset with correct parameters
            # First select all selected faces
            for f in bm.faces:
                f.select = f in selected_faces

            bmesh.update_edit_mesh(mesh)

            # Try to use inset considering normals
            try:
                # First inset - create inner face
                bpy.ops.mesh.inset(
                    thickness=self.inset_thickness,
                    depth=0,
                    use_individual=False,  # Important for uniform offset
                    use_boundary=True,
                    use_even_offset=True,
                    use_relative_offset=False,
                    use_edge_rail=False,
                    use_outset=False
                )

                # Extrude inward
                bpy.ops.mesh.extrude_region_move(
                    TRANSFORM_OT_translate={
                        "value": (0, 0, -self.extrude_depth),
                        "constraint_axis": (False, False, True),
                        "orient_type": 'NORMAL',
                        "orient_matrix": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
                        "orient_matrix_type": 'NORMAL',
                        "mirror": False,
                        "use_proportional_edit": False,
                        "proportional_edit_falloff": 'SMOOTH',
                        "proportional_size": 1,
                        "use_proportional_connected": False,
                        "use_proportional_projected": False,
                        "snap": False,
                        "snap_target": 'CLOSEST',
                        "snap_point": (0, 0, 0),
                        "snap_align": False,
                        "snap_normal": (0, 0, 0),
                        "gpencil_strokes": False,
                        "cursor_transform": False,
                        "texture_space": False,
                        "remove_on_cancel": False,
                        "release_confirm": False,
                        "use_accurate": False,
                        "use_automerge_and_split": False
                    }
                )

            except:
                # If first method fails, try alternative method
                self.report({'INFO'}, "Using alternative method...")

                # Restore selection
                for f in bm.faces:
                    f.select = f in selected_faces
                bmesh.update_edit_mesh(mesh)

                # Try different approach - extrude + scale
                bpy.ops.mesh.extrude_region_move(
                    TRANSFORM_OT_translate={
                        "value": (0, 0, -0.001),
                        "constraint_axis": (False, False, True)
                    }
                )

                # Scale to create inset effect
                bpy.ops.transform.shrink_fatten(
                    value=-self.inset_thickness,
                    use_even_offset=True,
                    mirror=False,
                    use_proportional_edit=False,
                    proportional_edit_falloff='SMOOTH',
                    proportional_size=1,
                    use_proportional_connected=False,
                    use_proportional_projected=False,
                    snap=False,
                    snap_target='CLOSEST',
                    release_confirm=True
                )

                # Extrude to required depth
                bpy.ops.mesh.extrude_region_move(
                    TRANSFORM_OT_translate={
                        "value": (0, 0, -self.extrude_depth + 0.001),
                        "constraint_axis": (False, False, True)
                    }
                )

            # Update mesh
            bmesh.update_edit_mesh(mesh)

            self.report(
                {'INFO'}, f"Created: Inset={self.inset_thickness}, Extrude={self.extrude_depth}")
            return {'FINISHED'}

        except Exception as e:
            self.report({'ERROR'}, f"Error: {str(e)}")
            import traceback
            traceback.print_exc()
            return {'CANCELLED'}

# Sidebar panel (N)


class INNER_FACE_EXTRUDE_PT_panel(bpy.types.Panel):
    bl_label = "Inner Face Extrude"
    bl_idname = "PT_InnerFaceExtrude"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Tool"
    bl_context = "mesh_edit"

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        # Instruction block
        box = layout.box()
        box.label(text="How to use:", icon='INFO')
        col = box.column(align=True)
        col.label(text="1. Select face(s)")
        col.label(text="2. Adjust parameters")
        col.label(text="3. Press Apply button")

        # Settings with sliders
        box = layout.box()
        box.label(text="Settings:", icon='SETTINGS')

        col = box.column(align=True)

        # Slider for Inset Thickness
        row = col.row(align=True)
        row.label(text="Inset Thickness:")
        row = col.row(align=True)
        row.prop(scene, "inner_extrude_inset", text="", slider=True)

        # Slider for Extrude Depth
        row = col.row(align=True)
        row.label(text="Extrude Depth:")
        row = col.row(align=True)
        row.prop(scene, "inner_extrude_depth", text="", slider=True)

        # Main button
        box = layout.box()
        op = box.operator("mesh.inner_face_extrude",
                          text="Apply",
                          icon='CHECKMARK')
        op.inset_thickness = scene.inner_extrude_inset
        op.extrude_depth = scene.inner_extrude_depth

        # Quick presets
        box = layout.box()
        box.label(text="Quick presets:", icon='PRESET')

        grid = box.grid_flow(row_major=True, columns=3,
                             even_columns=True, even_rows=True, align=True)

        op_small = grid.operator("mesh.inner_face_extrude", text="Small")
        op_small.inset_thickness = 0.05
        op_small.extrude_depth = 0.1

        op_medium = grid.operator("mesh.inner_face_extrude", text="Medium")
        op_medium.inset_thickness = 0.1
        op_medium.extrude_depth = 0.3

        op_large = grid.operator("mesh.inner_face_extrude", text="Large")
        op_large.inset_thickness = 0.2
        op_large.extrude_depth = 0.5

        # Usage tips
        box = layout.box()
        box.label(text="Tips:", icon='LIGHTBULB')
        col = box.column(align=True)
        col.label(text="• Works perfectly for flat faces")
        col.label(text="• For curved surfaces manual adjustment")
        col.label(text="  might be needed")

# Popup menu with settings


class INNER_FACE_EXTRUDE_MT_popup(bpy.types.Menu):
    bl_label = "Inner Face Extrude"
    bl_idname = "INNER_FACE_EXTRUDE_MT_popup"

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        layout.label(text="Settings:", icon='SETTINGS')
        layout.separator()

        col = layout.column(align=True)

        # Inset with slider
        row = col.row(align=True)
        row.label(text="Inset Thickness:")
        row = col.row(align=True)
        row.prop(scene, "inner_extrude_inset", text="", slider=True)

        layout.separator()

        # Extrude with slider
        row = col.row(align=True)
        row.label(text="Extrude Depth:")
        row = col.row(align=True)
        row.prop(scene, "inner_extrude_depth", text="", slider=True)

        layout.separator()

        # Apply button
        op = layout.operator("mesh.inner_face_extrude",
                             text="Apply",
                             icon='CHECKMARK')
        op.inset_thickness = scene.inner_extrude_inset
        op.extrude_depth = scene.inner_extrude_depth

# Adding to Mesh menu


def menu_func(self, context):
    self.layout.separator()
    self.layout.menu("INNER_FACE_EXTRUDE_MT_popup",
                     text="Inner Face Extrude",
                     icon='MOD_SOLIDIFY')

# Register properties


def register_properties():
    bpy.types.Scene.inner_extrude_inset = bpy.props.FloatProperty(
        name="Inset Thickness",
        default=0.1,
        min=0.001,
        max=1.0,
        step=0.01,
        precision=3,
        description="Offset from face edges"
    )

    bpy.types.Scene.inner_extrude_depth = bpy.props.FloatProperty(
        name="Extrude Depth",
        default=0.3,
        min=0.001,
        max=5.0,
        step=0.01,
        precision=3,
        description="Extrusion depth inward"
    )


def unregister_properties():
    del bpy.types.Scene.inner_extrude_inset
    del bpy.types.Scene.inner_extrude_depth


# Class list
classes = (
    INNER_FACE_EXTRUDE_OT_operator,
    INNER_FACE_EXTRUDE_PT_panel,
    INNER_FACE_EXTRUDE_MT_popup,
)

# Registration


def register():
    # Register classes
    for cls in classes:
        bpy.utils.register_class(cls)

    # Register properties
    register_properties()

    # Add to Mesh menu
    bpy.types.VIEW3D_MT_edit_mesh.append(menu_func)

    # Also add to context menu
    bpy.types.VIEW3D_MT_edit_mesh_context_menu.append(menu_func)

    print("Inner Face Extrude v1.2 registered!")


def unregister():
    # Remove from menu
    bpy.types.VIEW3D_MT_edit_mesh.remove(menu_func)
    bpy.types.VIEW3D_MT_edit_mesh_context_menu.remove(menu_func)

    # Unregister classes
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)

    # Remove properties
    unregister_properties()

    print("Inner Face Extrude removed!")


# For testing
if __name__ == "__main__":
    register()
