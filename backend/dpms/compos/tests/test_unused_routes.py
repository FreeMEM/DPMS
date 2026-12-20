"""Unused routes removed, voting results routes that returned 500, and stats for admins only."""

import pytest
from django.contrib.auth.models import Group
from django.urls import resolve
from rest_framework.test import APIClient

from dpms.compos.models import Compo, Edition, Production, StageControl, StageRunnerConfig
from dpms.users.models import User

pytestmark = pytest.mark.django_db


@pytest.fixture
def admin():
    user = User.objects.create_user(email="admin@example.com", password="x", username="admin")
    user.groups.add(Group.objects.get(name="DPMS Admins"))
    return user


@pytest.fixture
def control(admin):
    edition = Edition.objects.create(title="Party", description="", uploaded_by=admin)
    config = StageRunnerConfig.objects.create(edition=edition)
    return StageControl.objects.create(config=config)


def client_for(user=None):
    client = APIClient()
    if user:
        client.force_authenticate(user)
    return client


@pytest.mark.parametrize("action", ["set-countdown", "command"])
def test_removed_stage_control_actions_are_gone(admin, control, action):
    r = client_for(admin).post(f"/api/stage-control/{control.pk}/{action}/", {}, format="json")
    assert r.status_code == 404


@pytest.mark.parametrize(
    "action", ["next", "previous", "toggle-play", "reveal-next", "reset-reveal", "set-presentation", "navigate"]
)
def test_actions_used_by_live_control_still_exist(control, action):
    assert resolve(f"/api/stage-control/{control.pk}/{action}/")


def test_patch_still_sets_countdown_and_command(admin, control):
    r = client_for(admin).patch(
        f"/api/stage-control/{control.pk}/",
        {"countdown_target": "2030-01-01T00:00:00Z", "command": "pause"},
        format="json",
    )
    assert r.status_code == 200, r.content
    control.refresh_from_db()
    assert control.command == "pause"
    assert control.countdown_target.year == 2030


def test_stagerunner_production_detail_is_gone(admin, control):
    compo = Compo.objects.create(name="Demo", description="", created_by=admin)
    prod = Production.objects.create(
        title="P", authors="a", uploaded_by=admin, edition=control.config.edition, compo=compo
    )
    assert client_for().get(f"/api/stagerunner-data/production/{prod.pk}/").status_code == 404


@pytest.mark.parametrize("path", ["/api/voting-results/", "/api/voting-results/1/"])
def test_voting_results_list_and_detail_are_gone(path):
    assert client_for().get(path).status_code == 404


def test_voting_stats_needs_an_admin(admin, control):
    edition = control.config.edition
    path = f"/api/voting-results/stats/?edition={edition.pk}"
    assert client_for().get(path).status_code in (401, 403)
    scener = User.objects.create_user(email="s@example.com", password="x", username="s")
    assert client_for(scener).get(path).status_code == 403
    assert client_for(admin).get(path).status_code == 200


def test_edition_results_is_still_public(control):
    edition = control.config.edition
    r = client_for().get(f"/api/voting-results/edition_results/?edition={edition.pk}")
    assert r.status_code != 500
