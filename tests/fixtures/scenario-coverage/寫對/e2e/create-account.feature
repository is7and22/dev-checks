@XX-UC01
Feature: 建立帳號

  @XX-UC01-main
  Scenario: 平台管理者建立帳號
    Given 平台管理者 qa-admin 登入

  @XX-UC01-1a
  Scenario: 帳號名稱已存在
    Given 已有帳號 qa-new
