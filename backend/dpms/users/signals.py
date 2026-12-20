from django.apps import apps as global_apps
from django.contrib.auth.management import create_permissions
from django.db.models.signals import post_migrate

# Apps whose permissions are given to the DPMS groups.
PERMISSION_APPS = ("users", "compos")


def create_groups_and_permissions(sender, using="default", apps=global_apps, **kwargs):
    if sender.name != "dpms.users":
        return

    # Each app creates its permissions in its own post_migrate, and dpms.users
    # runs before dpms.compos: make sure they all exist before assigning them.
    for label in PERMISSION_APPS:
        create_permissions(
            global_apps.get_app_config(label), verbosity=0, using=using, apps=apps
        )

    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")

    groups_permissions = {
        "DPMS Admins": [
            "add_compo",
            "change_compo",
            "delete_compo",
            "view_compo",
            "add_edition",
            "change_edition",
            "delete_edition",
            "view_edition",
            "add_file",
            "change_file",
            "delete_file",
            "view_file",
            "add_hascompo",
            "change_hascompo",
            "delete_hascompo",
            "view_hascompo",
            "add_production",
            "change_production",
            "delete_production",
            "view_production",
            "add_profile",
            "change_profile",
            "delete_profile",
            "view_profile",
            "add_user",
            "change_user",
            "delete_user",
            "view_user",
        ],
        "DPMS Users": [
            "add_file",
            "change_file",
            "delete_file",
            "view_file",
            "add_production",
            "change_production",
            "delete_production",
            "view_production",
            "add_profile",
            "change_profile",
            "view_profile",
            "add_user",
            "change_user",
            "view_user",
        ],
    }

    for group_name, codenames in groups_permissions.items():
        group, _ = Group.objects.using(using).get_or_create(name=group_name)
        permissions = list(
            Permission.objects.using(using).filter(
                codename__in=codenames, content_type__app_label__in=PERMISSION_APPS
            )
        )
        for missing in sorted(set(codenames) - {p.codename for p in permissions}):
            print(f"El permiso '{missing}' no existe. Verifica los permisos.")
        # Only adds the missing ones, also to groups that already existed:
        # permissions given by hand are kept.
        group.permissions.add(*permissions)


# Conectar la señal
post_migrate.connect(
    create_groups_and_permissions, dispatch_uid="create_groups_and_permissions"
)
