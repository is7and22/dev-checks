@XX-UC02 @XX-UC02-2b
Feature: 停用帳號

  @XX-UC02-main
  Scenario: 平台管理者停用別人
    Given 平台管理者 qa-admin 登入

  @XX-UC02-1a
  Scenario: 列表是空的
    Given 沒有其他帳號

  @XX-UC02-2a
  Scenario: 要停用自己
    Given 平台管理者 qa-admin 登入

  @XX-UC02-3a
  Scenario: 取消最後一位平台管理者的標記
    Given 只有 qa-pm 是平台管理者
