"""DPMS groups get all their permissions, also when the group already existed."""

import pytest
from django.apps import apps
from django.contrib.auth.models import Group, Permission

from dpms.users.signals import create_groups_and_permissions

pytestmark = pytest.mark.django_db


def codenames(group_name):
    return set(Group.objects.get(name=group_name).permissions.values_list("codename", flat=True))


def test_fresh_database_groups_have_all_their_permissions():
    admins = codenames("DPMS Admins")
    users = codenames("DPMS Users")
    assert len(admins) == 28
    assert len(users) == 14
    assert {"add_compo", "change_edition", "view_production", "delete_file"} <= admins
    assert {"add_production", "view_file"} <= users


def test_existing_group_gets_missing_permissions_and_keeps_hand_added_ones():
    group = Group.objects.get(name="DPMS Admins")
    compo_perms = Permission.objects.filter(content_type__app_label="compos", codename__endswith="_compo")
    group.permissions.remove(*compo_perms)
    by_hand = Permission.objects.get(codename="view_group")
    group.permissions.add(by_hand)

    create_groups_and_permissions(apps.get_app_config("users"))

    after = codenames("DPMS Admins")
    assert {"add_compo", "change_compo", "delete_compo", "view_compo"} <= after
    assert "view_group" in after
    assert len(after) == 29
